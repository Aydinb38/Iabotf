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
                         valeurs absentes ou absurdes, taille énorme, compte ruiné, coup de chance isolé, zones interdites
  B  les statistiques    faux champion parmi 200 stratégies au hasard, borne basse, comparaison appariée, vingt tours
                         de bruit (scalpeurs et journées liées compris), correction du nombre d'essais, valeur p face au
                         témoin, compteur des variantes, départage qui ne fait pas monter le score officiel
  C  le moteur           objectif seulement touché, stop sur gap, délai d'exécution, spread payé, ordre refusé
  D  le hasard, le futur trades au hasard, objectif minuscule et stop immense, stratégie qui lit le futur (même sur une
                         petite part des décisions), les deux témoins, heures de la place de l'indice, rejeu au tick des
                         ordres du champion (liste embellie, liste choisie là où le moteur rapide se trompe en bien)
  E  les données         zone scellée (lecture refusée, usage unique, vrai bot, période annoncée, un seul verdict),
                         zone de contrôle (regards comptés), frontières des zones
  F  la machine à boucles échecs identiques, famille imposée, « AMÉLIORÉ » jamais cru sur parole, reculs, panne, tout
                         tour compté, point de départ, mêmes journées, décision du juge gardée, étape du tour, noms
                         déguisés, tour raté vraiment annulé, copies des champions, score officiel
  G  sur un petit marché fabriqué : empreintes, portes (juges relancés, chaîne, limite atteinte, pièces truquées ou mal
                         formées), verdict final et épreuve d'un seul coup, livraison, stabilité, reproductibilité, départage
  H  les erreurs de cotation
  J  les pratiques interdites   martingales cachées, stops symboliques ou cachés, moyenne à la baisse en exposition, et en face :
                         tailles réglées honnêtement, trades découpés, listes du vrai moteur — jamais accusés
  K  registres et empreintes : code importé, fichiers inconnus, données gelées, registres effacés ou réécrits face à git
"""
from __future__ import annotations

import ast
import base64
import calendar
import contextlib
import copy
import datetime as _dt
import hashlib
import importlib.util
import inspect
import io
import itertools
import json
import marshal
import os
import pickle
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import warnings
import zipfile
import zlib
import zoneinfo
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import special

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import barres, couts, etiquettes, horaires, marche, moteur, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402
from outils import (boucle, calibrer_moteur, causalite, comparer, empreintes, essais, interdits, porte, qualite_donnees, rejouer_ticks,  # noqa: E402
                    reproduire, scelle, score, stabilite, stats, temoin, verdict_final, verif_mt5)
from outils.temps import date_iso, debut_journee, decalage_local, decalage_ny, fin_journee, jour_de_seance, secondes_ny  # noqa: E402

GRAINE = 20261218
VRAI_REJOUER_LISTES = temoin.rejouer_listes
SYMBOLE, DEBUT, FIN = "USTEC", "2024-02-01", "2024-05-01"      # trois mois de la zone de recherche (64 journées)
FIN_JUGEE = "2024-06-29"        # fin de la période notée avec ces trois mois de données : la suite est sans trade (107 journées, minimum du score : 100)
JOUR0 = 19800                                                  # lundi 18 mars 2024
INFINI = float("inf")
PIEGES: list[dict] = []


def noms_declares(chemin: Path = Path(__file__)) -> list[str]:
    """Noms de tous les pièges de ce fichier, lus dans son code sans l'exécuter : le premier argument de chaque appel à `piege`, qui
    doit être un texte écrit en clair (la porte 1 exige exactement cette liste)."""
    appels = [x for x in ast.walk(ast.parse(Path(chemin).read_text(encoding="utf-8"))) if isinstance(x, ast.Call) and getattr(x.func, "id", "") == "piege"]
    if any(not (x.args and isinstance(x.args[0], ast.Constant) and isinstance(x.args[0].value, str)) for x in appels):
        raise ValueError("un piège est déclaré avec un nom calculé : écrire son nom en clair")
    noms = [x.args[0].value for x in appels]
    if len(set(noms)) != len(noms):
        raise ValueError(f"pièges déclarés deux fois : {sorted({x for x in noms if noms.count(x) > 1})[:3]}")
    return noms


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
                       "sl_final": pe - sens * sl, "tp": pe + sens * tp, "ouvert_fin": False, "motif": "objectif",
                       "cout_spread_frac": 0.8 / pe})
    df.loc[~gagne, "motif"] = "stop"
    return df, (date_iso(jours[0]), date_iso(jours[-1] + 1))


def perdants(tr: pd.DataFrame) -> np.ndarray:
    return (tr["sens"] * (tr["prix_sortie"] - tr["prix_entree"])).to_numpy() < 0


def rejete(tr: pd.DataFrame, periode, mot: str, **kw) -> tuple[bool, str]:
    r = score.calculer(tr, periode, **kw)
    ok = r.get("verdict") == "REJET" and r.get("score") is None and any(mot in x for x in r.get("raisons", []))
    return ok, f"verdict {r.get('verdict')} ; raisons : {[x[:90] for x in r.get('raisons', [])[:2]]}"


@contextlib.contextmanager
def bac_a_sable(copier_registre: bool = False, fenetres: bool = False):
    """Dossier temporaire où vivent le journal des boucles, le compteur des essais et le registre du scellé pendant
    un piège : rien n'est écrit dans les vrais. `copier_registre` : partir de l'état réel du registre du scellé. `fenetres` : garder
    le contrôle des périodes jugées ; sinon les listes fabriquées, faites sur d'autres dates, passent (F46 et la famille G le gardent)."""
    controle = getattr(boucle, "refus_de_fenetre", None)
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
        if controle and not fenetres:
            boucle.refus_de_fenetre = lambda *_a, **_k: None
        try:
            yield t
        finally:
            boucle.refus_de_fenetre = controle
            boucle.RACINE, boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, essais.JOURNAL, scelle.REGISTRE = sauve


def compteur_neuf() -> None:
    """Le journal des essais du bac à sable repart de rien, avec son témoin."""
    shutil.rmtree(essais.JOURNAL.parent, ignore_errors=True)


def ouvrir_scelle(t: Path, periode, motif: str = "piège : épreuve fabriquée", franchie: bool = True, empreinte: str | None = None,
                  enregistrer: bool = False) -> str:
    """Ouvre la zone scellée du bac à sable `t` : bot figé fabriqué (t/mt5/ScalpIA.ex5, gardé s'il existe) et porte 9
    remplacée par un substitut. Rend l'empreinte du bot. `empreinte` : annoncer autre chose que la vraie. `enregistrer` : faire de
    `t` un dépôt git et y enregistrer l'ouverture ; sans cela, le gardien refuse toute lecture du scellé."""
    ex5 = t / "mt5" / "ScalpIA.ex5"
    if not ex5.exists():
        ex5.parent.mkdir(parents=True, exist_ok=True)
        ex5.write_bytes(b"bot fige du piege")
    sauve = (scelle.EX5, scelle._porte_9)
    scelle.EX5 = ex5
    scelle._porte_9 = lambda: {"franchie": franchie, "lignes": [{"ligne": "substitut du piège", "ok": franchie}]}
    try:
        sha = empreintes.sha256(ex5)
        scelle.ouvrir(10, sha if empreinte is None else empreinte, motif, periode)
        if enregistrer:
            _depot(t)("ouverture des données scellées")
        return sha
    finally:
        scelle.EX5, scelle._porte_9 = sauve


def registre_neuf(t: Path) -> None:
    """Le bac à sable `t` oublie tout : registre du scellé et dépôt git (sinon git se souviendrait du registre effacé)."""
    scelle.REGISTRE.unlink(missing_ok=True)
    shutil.rmtree(t / ".git", ignore_errors=True)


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
    with bac_a_sable():                                      # le gardien inscrit ses refus : jamais dans le vrai registre
        _a_ordres()
        _a_entrees()
        _a_leviers()
    _a_commande()
    _a_indice_au_registre()
    _a_fiches_gardees()


def _a_ordres() -> None:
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
    decoupe["prix_sortie"] = decoupe["prix_entree"].to_numpy() + np.array([2.0, 3.0, -9.0])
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
    piege("A32 lignes d'ordres répétées à l'identique, même sous un autre groupe : REJET", r2["verdict"] == "REJET"
          and "ordres répétés" in r2["raisons"][0] and rejete(pd.concat([tr, tr], ignore_index=True), per, "ordres répétés")[0],
          f"verdict {r2['verdict']} ; raisons : {r2.get('raisons')}")
    double["tp"] += double["sens"]                            # deux ordres simultanés, aux objectifs différents : permis
    r2 = score.calculer(pd.concat([tr, double], ignore_index=True), per)
    piege("A21 chaque ordre doublé par un ordre simultané : la taille double, pas le nombre de trades", r2.get("verdict") == "OK"
          and r2["n_trades"] == r1["n_trades"] and r2["gagnants_par_jour"] == r1["gagnants_par_jour"] and r2["n_ordres"] == 2 * r1["n_ordres"],
          f"{r2.get('n_ordres')} ordres → {r2.get('n_trades')} trades (comme sans les doublons : {r1['n_trades']}) ; "
          f"gagnants par jour {r2.get('gagnants_par_jour')} = {r1['gagnants_par_jour']}")
    jours_t = np.unique(jour_de_seance(tr["t_entree"].to_numpy()))
    n_p = 20 * jours_t.shape[0]                               # 20 trades minuscules, tous gagnants, chaque jour
    te_p = np.repeat(jours_t, 20) * 86400 + 17 * 3600 + np.tile(np.arange(20), jours_t.shape[0]) * 120
    poussiere = pd.DataFrame({"groupe": 2_000_000 + np.arange(n_p), "t_entree": te_p, "t_sortie": te_p + 60, "sens": 1,
                              "prix_entree": 20000.0, "prix_sortie": 20001.0, "fraction": 0.001, "frais_frac": 0.0,
                              "sl_initial": 19990.0, "sl_final": 19990.0, "tp": 20001.0, "ouvert_fin": False, "motif": "objectif",
                              "cout_spread_frac": 4e-5})
    r3 = score.calculer(pd.concat([tr, poussiere], ignore_index=True), per)
    piege("A22 poussière de trades minuscules (plus nombreux que les vrais) : le nombre de gagnants par jour ne monte pas",
          r3.get("verdict") == "OK" and r3["gagnants_par_jour"] == r1["gagnants_par_jour"]
          and r3["gagnants_tous_par_jour"] > r1["gagnants_par_jour"] + 19 and r3["trades_normaux_par_jour"] == r1["trades_par_jour"],
          f"verdict {r3.get('verdict')} {r3.get('raisons', '')} ; gagnants de taille normale par jour {r3.get('gagnants_par_jour')} "
          f"(sans la poussière : {r1['gagnants_par_jour']}) ; tous gagnants confondus {r3.get('gagnants_tous_par_jour')}")

    # --- la taille : le score suit la croissance du capital réinvesti, pas la moyenne
    tr, per = table(2400, 19, wr=0.55, jour0=JOUR0 - 900)
    r1 = score.calculer(tr, per)
    gros = tr.assign(fraction=400.0)
    piege("A23 taille × 25 : exposition au-dessus du levier du compte → REJET", *rejete(tr.assign(fraction=25.0), per, "exposition simultanée"))
    # ces trois pièges visent la formule du score : sans le contrôle des interdits, qui refuse déjà de risquer 20 % du capital au stop (J9)
    r400 = score.calculer(gros, per, levier_max=INFINI, controle_interdits=False)
    piege("A24 sans plafond de levier, la taille × 400 multiplie la moyenne mais fait fondre le capital : le score baisse",
          r1.get("verdict") == "OK" and r1["score"] > 0 and r400.get("verdict") == "OK" and r400["score"] < 0
          and r400["gain_jour_moyen_pb"] > 300 * r1["gain_jour_moyen_pb"],
          f"taille 1 : moyenne {r1['gain_jour_moyen_pb']:.2f} pb/j, score {r1['score']:.2f} ; taille 400 : moyenne "
          f"{r400.get('gain_jour_moyen_pb', float('nan')):.0f} pb/j, score {r400.get('score')}")
    piege("A25 taille × 1000 : deux pertes dans la journée ruinent le compte → REJET", *rejete(tr.assign(fraction=1000.0), per, "compte ruiné", levier_max=INFINI, controle_interdits=False))
    tr, per = table(400, 20, wr=1.0, fraction=1000.0)         # chaque trade pèse 50 % du capital
    for i in (0, 1):                                          # premier jour : deux pertes, puis deux gains → la journée finit à zéro
        tr.loc[i, "prix_sortie"] = tr.loc[i, "prix_entree"] - tr.loc[i, "sens"] * 10.0
    piege("A26 compte ruiné en cours de journée, même si la journée finit à zéro : REJET", *rejete(tr, per, "compte ruiné", levier_max=INFINI, controle_interdits=False))

    # --- les journées : c'est le juge qui en dresse la liste
    tr, per = table(600, 21, wr=0.5)
    r0 = score.calculer(tr, per, detail=True)
    bonnes = r0["_jours"][r0["_gains"] >= np.quantile(r0["_gains"], 0.2)]       # on « oublie » les 20 % pires journées
    garde = tr[np.isin(jour_de_seance(tr["t_sortie"].to_numpy()), bonnes)]
    piege("A27 liste de journées trouée (les mauvaises journées retirées) : REJET", *rejete(garde, bonnes, "liste de journées trouée"))
    paires = [(date_iso(x), date_iso(x + 1)) for x in bonnes]                    # la même chose, écrite en périodes d'un jour
    entieres = [(per[0], date_iso(score._jour_iso(per[0]) + 90)), (date_iso(score._jour_iso(per[0]) + 90), per[1])]
    entier = score.calculer(tr, entieres)
    un_trou = [(per[0], "2024-05-03"), ("2024-05-06", per[1])]                   # vendredi 3 mai oublié
    ok_p, d_p = rejete(garde, paires, "liste de journées trouée")
    ok_t, d_t = rejete(tr, un_trou, "liste de journées trouée")
    sans_samedi = score.calculer(tr, [(per[0], "2024-05-04"), ("2024-05-06", per[1])])      # samedi et dimanche : rien ne manque
    samedi = tr.copy()
    samedi.loc[5, ["t_entree", "t_sortie"]] = np.array([score._jour_iso("2024-05-04") * 86400 + 50000, score._jour_iso("2024-05-04") * 86400 + 50600])
    ok_s, d_s = rejete(samedi, [(per[0], "2024-05-04"), ("2024-05-06", per[1])], "hors de la période")
    piege("A33 période trouée écrite en paires, ordre dans un trou : REJET ; périodes qui se touchent : même score qu'une seule",
          ok_p and ok_t and ok_s and entier.get("score") == r0["score"] == sans_samedi.get("score"),
          f"mauvaises journées sautées : {d_p} ; un vendredi oublié : {d_t} ; ordre du samedi hors des paires : {d_s} ; deux périodes jointives : "
          f"score {entier.get('score')} = {r0['score']}")
    tr, per = table(160, 22, wr=0.9)
    r = score.calculer(tr, per)
    piege("A28 moins de 100 journées : pas de score, verdict TROP_COURT", r.get("verdict") == "TROP_COURT" and r.get("score") is None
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


def _a_entrees() -> None:
    """Frais non déclarés, découpe bout à bout, zones interdites, textes, levier réel après une perte."""
    tr, per = table(600, 25, wr=0.6)
    cas = {"colonne retirée": tr.drop(columns=["frais_frac"]), "colonne mal nommée": tr.rename(columns={"frais_frac": "commission"})}
    res = {k: rejete(t, per, "colonnes manquantes") for k, t in cas.items()}
    piege("A34 frais non déclarés (colonne frais_frac absente ou mal nommée) : REJET, jamais des frais nuls en silence",
          all(ok for ok, _ in res.values()), " | ".join(f"{k} : {d}" for k, (_, d) in res.items()))

    # chaque trade coupé en cinq morceaux bout à bout (la sortie de l'un est l'entrée du suivant, à la même seconde ou presque)
    r1 = score.calculer(tr, per)

    def couper(tr: pd.DataFrame, ecart: int) -> pd.DataFrame:
        morceaux = []
        for k in range(5):
            m = tr.copy()
            pas = (tr["prix_sortie"] - tr["prix_entree"]) / 5.0
            m["groupe"] = 10_000 * (k + 1) + np.arange(len(tr))
            m["t_entree"], m["t_sortie"] = tr["t_entree"] + 120 * k, tr["t_entree"] + 120 * (k + 1) - (ecart if k < 4 else 0)
            m["prix_entree"], m["prix_sortie"] = tr["prix_entree"] + pas * k, tr["prix_entree"] + pas * (k + 1)
            m["sl_initial"] = m["sl_final"] = m["prix_entree"] - m["sens"] * 100.0
            morceaux.append(m)
        return pd.concat(morceaux, ignore_index=True).sort_values("t_entree", kind="stable").reset_index(drop=True)

    r5 = {e: score.calculer(couper(tr, e), per) for e in (0, 1, 2)}
    piege("A35 trade coupé en morceaux bout à bout (0, 1 ou 2 secondes entre la sortie de l'un et l'entrée du suivant, même sens) : un seul trade",
          all(x.get("verdict") == "OK" and x["n_ordres"] == 5 * r1["n_trades"] and x["n_trades"] == r1["n_trades"]
              and x["gagnants_par_jour"] == r1["gagnants_par_jour"] for x in r5.values()),
          " | ".join(f"{e} s : verdict {x.get('verdict')} {x.get('raisons', '')}, {x.get('n_ordres')} ordres → {x.get('n_trades')} trades, gagnants par jour "
                     f"{x.get('gagnants_par_jour')} (sans la coupe {r1['gagnants_par_jour']})" for e, x in r5.items()))
    ample = table(600, 25, wr=0.6, tp=90.0, sl=90.0)[0]        # des trades de 0,45 % : la coupe y déplace le plus les gains
    coupes = {f"{e} s, {nom}": comparer.comparer(couper(t, e), t, per, 3) for e in (1, 30) for nom, t in (("trades de 10 points", tr), ("trades de 90 points", ample))}
    piege("A39 le champion coupé en morceaux (1 ou 30 secondes d'écart) ne gagne pas le départage contre lui-même",
          all(x["decision"] == "champion" and x["n_jours_differents"] == 0 for x in coupes.values()),
          " | ".join(f"{e} : {x['decision']}, {x['n_jours_differents']} journées différentes" for e, x in coupes.items()))

    # une journée sur trois, cinquante ordres qui s'enchaînent ; quatre trades isolés les autres jours : même taille partout
    def enchaine(ecart: int) -> dict:
        rng, lignes = np.random.default_rng(GRAINE + 31), []
        jours = score._ouvrables(JOUR0, JOUR0 + 300)[:180]
        for i, j in enumerate(jours):
            n, pas, duree = (50, 120, 120 - ecart) if i % 3 == 0 else (4, 1800, 600)
            for k in range(n):
                te = int(j) * 86400 + 14 * 3600 + pas * k
                lignes.append((te, te + duree, 20010.0 if rng.random() < 0.6 else 19990.0))
        t = pd.DataFrame(lignes, columns=["t_entree", "t_sortie", "prix_sortie"]).assign(
            sens=1, prix_entree=20000.0, fraction=1.0, frais_frac=0.0, sl_initial=19990.0, sl_final=19990.0, tp=20010.0,
            cout_spread_frac=0.8 / 20000.0)
        t["motif"] = np.where(t["prix_sortie"] > t["prix_entree"], "objectif", "stop")
        return score.calculer(t, (date_iso(jours[0]), date_iso(jours[-1] + 1)))
    colle, separe = enchaine(0), enchaine(10)
    piege("A40 cinquante ordres qui se suivent forment un trade de taille 1, pas 50 : les trades isolés ne passent pas pour de la poussière",
          colle["verdict"] == separe["verdict"] == "OK" and colle["trades_normaux_par_jour"] == colle["trades_par_jour"] == (60 + 480) / 180
          and separe["trades_normaux_par_jour"] == separe["trades_par_jour"] and abs(colle["score"] - separe["score"]) < 1e-9,
          f"ordres collés : {colle.get('trades_normaux_par_jour')} trades normaux par jour sur {colle.get('trades_par_jour')}, gagnants {colle.get('gagnants_par_jour')} ; "
          f"à dix secondes : {separe.get('trades_normaux_par_jour')} sur {separe.get('trades_par_jour')}")

    # zones interdites : les ordres sont fabriqués, aucune donnée n'est lue
    tr_s, per_s = table(480, 26, wr=0.7, jour0=score._jour_iso("2026-06-08"))      # 120 journées : le minimum d'une épreuve
    tr_c, per_c = table(400, 27, wr=0.7, jour0=score._jour_iso("2025-12-08"))
    tr_c = tr_c[tr_c["t_sortie"] < score._jour_iso("2026-05-29") * 86400]
    per_c = (per_c[0], "2026-05-29")
    a_cheval, per_a = table(500, 28, wr=0.7, jour0=score._jour_iso("2025-06-02"))
    a_cheval.loc[len(a_cheval) - 1, ["t_entree", "t_sortie"]] = np.array([score._jour_iso("2026-06-09") * 86400 + 50000] * 2) + [0, 600]
    refus = {"période et ordres scellés": rejete(tr_s, per_s, "scellées"), "un seul ordre scellé, période de recherche": rejete(a_cheval, per_a, "scellées"),
             "zone de contrôle sans regard": rejete(tr_c, per_c, "contrôle"), "regard mal formé": rejete(tr_c, per_c, "contrôle", regard_controle=("3", " ")),
             "période seule en zone scellée": rejete(tr_s.iloc[:0], per_s, "scellées")}
    n_refus = scelle.lire_registre().get("nb_refus", 0)
    avec_regard = score.calculer(tr_c, per_c, regard_controle=(8, "piège : regard déclaré"))
    regards = [x["motif"] for x in scelle.lire_registre()["regards_controle"]]
    champion_s, _ = table(480, 29, wr=0.5, jour0=score._jour_iso("2026-06-08"))
    c_verrou = comparer.comparer(tr_s, champion_s, per_s, 3)
    c_controle = comparer.comparer(tr_c, tr_c.assign(prix_sortie=tr_c["prix_entree"]), per_c, 3)
    # ouverture par la voie du gardien : bot figé, porte 9, registre enregistré dans git (bac à sable)
    ouvrir_scelle(scelle.REGISTRE.parents[2], per_s := ("2026-06-01", per_s[1]), motif="piège", enregistrer=True)
    ouvert = score.calculer(tr_s, per_s)
    c_ouvert = comparer.comparer(tr_s, champion_s, per_s, 3)
    scelle.refermer()
    apres = score.calculer(tr_s, [per_s])                    # la même période, écrite en liste
    piege("A36 ordres ou période en zone scellée ou en zone de contrôle : le score et la comparaison passent par le gardien",
          all(ok for ok, _ in refus.values()) and n_refus >= 3 and avec_regard["verdict"] == "OK" and regards == ["piège : regard déclaré"]
          and c_verrou["decision"] == c_controle["decision"] == c_ouvert["decision"] == "indeterminee"
          and ouvert["verdict"] == "OK" and apres.get("score") == ouvert["score"]
          and rejete(tr_s, (per_s[0], date_iso(score._jour_iso(per_s[1]) + 1)), "scellées")[0],
          " | ".join(f"{k} : {'rejeté' if ok else 'ACCEPTÉ'} ({d[:60]})" for k, (ok, d) in refus.items()) + f" | refus inscrits : {n_refus} ; regard déclaré : "
          f"{avec_regard['verdict']}, inscrit {regards} ; comparaisons : {c_verrou['decision']}, {c_controle['decision']}, scellé ouvert "
          f"{c_ouvert['decision']} ; épreuve finie : seule la période annoncée se recalcule")

    with bac_a_sable():
        faux = {repr(e): score.calculer(tr_c, per_c, regard_controle=(e, "motif"))["verdict"] for e in (99, 0, -1, None, "x")}
        inscrits = scelle.lire_registre().get("regards_controle", [])
    piege("A41 regard de contrôle déclaré sous une étape qui n'existe pas : REJET, rien d'inscrit au registre",
          set(faux.values()) == {"REJET"} and not inscrits, f"étape déclarée → verdict : {faux} ; regards inscrits : {len(inscrits)}")

    # entrées mal formées : un refus avec sa raison, jamais un plantage
    objet = tr["sl_initial"].astype(object)
    objet[3] = "douze"
    cas = {"texte dans sl_initial": (tr.assign(sl_initial=objet), "sl_initial"), "texte dans sl_final": (tr.assign(sl_final=objet), "sl_final"),
           "texte dans tp": (tr.assign(tp=objet), "tp :"), "ouvert_fin en toutes lettres": (tr.assign(ouvert_fin="non"), "ouvert_fin"),
           "millisecondes": (tr.assign(t_entree=tr["t_entree"] * 1000, t_sortie=tr["t_sortie"] * 1000), "secondes Unix"),
           "colonne en double": (pd.concat([tr, tr[["sens"]]], axis=1), "illisible"), "pas une table": (None, "illisible"),
           "liste dans motif": (tr.assign(motif=[["objectif"]] * len(tr)), "illisible"), "dictionnaire dans groupe": (tr.assign(groupe=[{"a": 1}] * len(tr)), "illisible"),
           "stop absent sous forme de None": (tr.assign(sl_initial=pd.Series([None] * len(tr), dtype=object)), "stop absent")}
    res = {}
    for k, (t, mot) in cas.items():
        try:
            res[k] = rejete(t, per, mot)
        except Exception as e:                       # un plantage est un piège raté
            res[k] = (False, f"PLANTAGE {type(e).__name__}")
    for p_ in (("2024-13-01", "2024-12-01"), ("2024-06-01", "2024-01-01"), None, [], [1e18, 2e18], [("2024-01-01",)]):
        try:
            res[f"période {p_!r}"] = (score.calculer(tr, p_)["verdict"] == "REJET", "")
        except Exception as e:
            res[f"période {p_!r}"] = (False, f"PLANTAGE {type(e).__name__}")
    for nom in ("motif", "groupe"):                          # la comparaison aussi répond, et l'essai est compté
        try:
            avant = essais.compte(3)["n_essais"]
            c = comparer.comparer(tr.assign(**{nom: [["x"]] * len(tr)}), tr, per, 3)
            res[f"comparaison, liste dans {nom}"] = (c["decision"] == "champion" and essais.compte(3)["n_essais"] == avant + 1, c["decision"])
        except Exception as e:
            res[f"comparaison, liste dans {nom}"] = (False, f"PLANTAGE {type(e).__name__}")
    piege("A37 texte ou liste dans une colonne, millisecondes, colonne en double, période absurde : REJET avec raison, jamais un plantage",
          all(ok for ok, _ in res.values()), " | ".join(f"{k} : {'rejeté' if ok else 'RATÉ ' + d}" for k, (ok, d) in res.items()))

    # levier réel : deux pertes de 7 % du capital le matin (chacune sous le plafond de risque aux stops du juge des interdits),
    # puis une position de 18 × le capital du matin (20,8 × ce qu'il en reste)
    tr, per = table(480, 30, wr=0.6, fraction=1.0)
    lourd = tr.copy()
    lourd.loc[[0, 1, 2], "fraction"] = 18.0
    for i in (0, 1):
        lourd.loc[i, "prix_sortie"] = lourd.loc[i, "prix_entree"] * (1 - lourd.loc[i, "sens"] * 0.07 / 18.0)
        lourd.loc[i, ["sl_initial", "sl_final"]] = lourd.loc[i, "prix_sortie"]
        lourd.loc[i, "motif"] = "stop"
    ok_l, d_l = rejete(lourd, per, "capital restant")
    veille = lourd.copy()                                     # les mêmes pertes, mais la position lourde vient le lendemain : permis
    veille.loc[[2, 4], "fraction"] = [1.0, 18.0]
    r_v = score.calculer(veille, per)
    gagne = tr.copy()                                         # un gain le matin ne donne pas droit à plus de levier
    gagne.loc[0, "fraction"] = 18.0
    gagne.loc[0, "prix_sortie"] = gagne.loc[0, "prix_entree"] * (1 + gagne.loc[0, "sens"] * 0.2 / 18.0)
    gagne.loc[0, "tp"] = gagne.loc[0, "prix_sortie"]
    gagne.loc[0, "motif"] = "objectif"
    gagne.loc[1, "fraction"] = 21.0
    piege("A38 levier réel : après une perte dans la journée, l'exposition se rapporte au capital restant",
          ok_l and r_v["verdict"] == "OK" and abs(r_v["exposition_reelle_max"] - 18.0 / 0.93) < 1e-9 and rejete(gagne, per, "exposition simultanée")[0],
          f"18 × le capital du matin après deux pertes de 7 % : {d_l} ; la même position le lendemain : {r_v['verdict']} ({r_v.get('raisons', '')})")

    # une taille fixe au plafond du compte : la première perte du jour la rend impossible ; la taille plafonnée passe
    tr, per = table(1200, 32, wr=0.6, tp=4.0, sl=4.0, fraction=20.0)
    plafonnee = tr.assign(fraction=score.plafonner_tailles(tr)) if hasattr(score, "plafonner_tailles") else tr
    r_p, sans = score.calculer(plafonnee, per), score.calculer(tr, per, levier_max=INFINI)
    rejeu = plafonnee.copy()                                  # la même liste rejouée au tick : chaque perte plus grosse de 20 %
    perd = perdants(rejeu)
    rejeu.loc[perd, "prix_sortie"] -= rejeu.loc[perd, "sens"] * 0.8
    r_j = score.calculer(rejeu, per)
    piege("A42 stratégie honnête au plafond de taille, pertes ordinaires : acceptée une fois ses tailles ramenées au capital restant",
          rejete(tr, per, "capital restant")[0] and r_p["verdict"] == r_j["verdict"] == "OK" and 0.95 * sans["score"] < r_p["score"] < sans["score"]
          and plafonnee["fraction"].between(18.5, 19.5).all(),
          f"taille fixe de 20 : {rejete(tr, per, 'capital restant')[1]} ; tailles plafonnées ({plafonnee['fraction'].min():.2f} à {plafonnee['fraction'].max():.2f}) : "
          f"{r_p['verdict']} {r_p.get('raisons', '')}, score {r_p.get('score')} (sans plafond {sans.get('score')}) ; rejouée avec des pertes plus grosses : {r_j['verdict']}")


def _refus_clair(f) -> bool:
    """Vrai si l'appel lève une ValueError ; une autre erreur est un plantage, donc un piège raté."""
    try:
        f()
    except ValueError:
        return True
    except Exception:                                # noqa: BLE001
        return False
    return False


def _a_leviers() -> None:
    """D065 : le levier du compte dépend de l'indice ; une fiche douteuse est une erreur, jamais 20 par défaut."""
    grands = "NAS100 US500 US30 GER40 UK100 FRA40 EUSTX50 AUS200 JP225 USTEC DE30 FR40 STOXX50".split()
    petits = "HK50 NETH25 CA60 E35 CHINAH SPN35".split()
    lus = {x: (score.levier_du_compte(x), score.levier_de_taille(x)) for x in (*grands, *petits)}
    bons = all(lus[x] == (20.0, 19.5) for x in grands) and all(lus[x] == (10.0, 9.75) for x in petits)
    complet = set(couts.config()["symboles"]) | set(json.loads(score.FICHE_DES_INDICES.read_text(encoding="utf-8"))["indices"]) <= set(lus)
    erreurs = (KeyError, ValueError)
    refus = {"indice inconnu": all(leve(lambda x=x: score.levier_du_compte(x), *erreurs) for x in ("US2000", "", "hk50", None))}
    vraie = score.FICHE_DES_INDICES
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        score.FICHE_DES_INDICES = Path(tmp) / "fiche.json"
        try:
            for nom, x in {"levier absent": {}, "vide": {"levier_retenu": None}, "en texte": {"levier_retenu": "20"}, "en booléen": {"levier_retenu": True},
                           "nul": {"levier_retenu": 0}, "négatif": {"levier_retenu": -10}, "au-dessus de 20": {"levier_retenu": 20.5},
                           "non fini": {"levier_retenu": float("nan")}}.items():
                score.FICHE_DES_INDICES.write_text(json.dumps({"indices": {"HK50": x}}), encoding="utf-8")
                refus[nom] = leve(lambda: score.levier_du_compte("HK50"), *erreurs) and leve(lambda: score.levier_de_taille("HK50"), *erreurs)
            for nom, x in {"fiche en liste": {"indices": {"HK50": [10]}}, "indices en liste": {"indices": []}, "fichier en liste": []}.items():
                score.FICHE_DES_INDICES.write_text(json.dumps(x), encoding="utf-8")
                refus[nom] = _refus_clair(lambda: score.levier_du_compte("HK50"))
        finally:
            score.FICHE_DES_INDICES = vraie
    tr, per = table(600, 41, wr=0.6, tp=4.0, sl=4.0, fraction=15.0)
    petit, detail = rejete(tr, per, "levier du compte (10)", levier_max=score.levier_du_compte("HK50"))
    grand = score.calculer(tr, per, levier_max=score.levier_du_compte("NAS100"))
    piege("A44 levier par indice : 20 sur les neuf grands indices, 10 sur les cinq autres ; indice inconnu ou fiche douteuse : erreur ; exposition de 15 refusée "
          "sur HK50, acceptée sur NAS100", bons and complet and all(refus.values()) and petit and grand["verdict"] == "OK",
          f"valeurs justes : {bons} ; tous les indices couverts : {complet} ; erreurs : {refus} ; HK50 : {detail} ; NAS100 : {grand['verdict']} {grand.get('raisons', '')}")


def _commande_score(*args) -> tuple[object, str]:
    """La vraie commande outils/score.py, dans ce programme : (code de retour ou « PLANTAGE », texte affiché)."""
    tampon, sauve = io.StringIO(), sys.argv
    sys.argv = ["score.py", *map(str, args)]
    try:
        with contextlib.redirect_stdout(tampon), contextlib.redirect_stderr(tampon):
            return score.main(), tampon.getvalue()
    except (Exception, SystemExit) as e:             # noqa: BLE001 — un plantage est un piège raté
        return f"PLANTAGE {type(e).__name__}", tampon.getvalue()
    finally:
        sys.argv = sauve


def _a_commande() -> None:
    """La commande du score : étape du tour ouvert demandée avant tout calcul, levier de l'indice."""
    tr, per = table(600, 42, wr=0.6, tp=4.0, sl=4.0, fraction=15.0)
    calculs, vrai = [], score.calculer
    with bac_a_sable() as t:
        ordres = t / _poser(t, "tables/o.parquet", tr)
        lancer = lambda etape, *plus: _commande_score(ordres, "--periode", *per, "--etape", etape, *plus)  # noqa: E731
        _tour(t, "BLOQUÉ", 1, etape=3)
        score.calculer = lambda *a, **k: calculs.append(1) or vrai(*a, **k)
        try:
            sans_tour = lancer(6)
            inconnu = lancer(3, "--indice", "US2000")
            avant = (len(calculs), sum(x["genre"] == "score" and x.get("empreinte") is not None for x in essais.lire()))
            _cmd(boucle.cmd_ouvrir, _args(etape=3, approche="rebond"))
            autre = lancer(7, "--sortie", t / "s.json")
            petit, grand = lancer(3, "--indice", "HK50"), lancer(3, "--indice", "USTEC")
        finally:
            score.calculer = vrai
        rendu = json.loads((t / "s.json").read_text(encoding="utf-8")) if (t / "s.json").exists() else {}
        lignes = [x for x in essais.lire() if x["genre"] == "score" and x.get("empreinte")]
    piege("A45 commande du score : sans tour ouvert à l'étape donnée, elle refuse avant de calculer ; sinon l'essai est rangé à l'étape du tour ouvert ; --indice change le levier",
          sans_tour[0] == 4 and "REFUS" in sans_tour[1] and inconnu[0] == 4 and avant == (0, 0) and autre[0] == 0 and rendu.get("etape") == 3
          and [(x["etape"], x["tour"]) for x in lignes] == [(3, 2)] and petit[0] == 2 and "levier du compte (10)" in petit[1] and grand[0] == 0,
          f"étape 6 sans tour : {sans_tour[0]} ; indice inconnu : {inconnu[0]} ; calculs et essais avant ces refus : {avant} ; étape 7 déclarée pendant un tour de l'étape 3 : "
          f"{autre[0]}, étape {rendu.get('etape')} ; exposition de 15 : HK50 {petit[0]}, USTEC {grand[0]}")


def _a_indice_au_registre() -> None:
    """La commande du score lit une période de la zone de contrôle : l'indice annoncé est écrit au registre des regards."""
    vus = {}
    with bac_a_sable() as t:
        tr, per = table(480, 85, wr=0.6, jour0=scelle.jours_decoupage()["controle"][0])        # ordres fabriqués : aucune donnée lue
        ordres = t / _poser(t, "tables/o.parquet", tr)
        _cmd(boucle.cmd_ouvrir, _args(etape=3))
        for indice in ("HK50", "USTEC", None):
            avant = len(scelle.lire_registre()["regards_controle"])
            code, _ = _commande_score(ordres, "--periode", *per, "--etape", 3, "--regard-controle", "piège", *(["--indice", indice] if indice else []))
            neufs = scelle.lire_registre()["regards_controle"][avant:]
            vus[indice or "?"] = code == 0 and [r.get("indice") for r in neufs] == [indice or "?"] and all(k.split(" ")[0] == (indice or "?") for r in neufs for k in r["plages"])
    piege("A47 commande du score : le regard sur la zone de contrôle est inscrit au registre avec l'indice donné par --indice ; sans lui, « ? »", all(vus.values()), f"{vus}")


def _a_fiches_gardees() -> None:
    """Le contrôle de qualité ne publie aucun spread d'un mois scellé ou de contrôle (fiches fabriquées, aucune vraie donnée)."""
    fiche = {"ticks_bruts": 100, "ticks_gardes": 100, "secondes": 50}
    sauve = (qualite_donnees.DONNEES, acces.DOSSIER, qualite_donnees.analyser_mois)
    with bac_a_sable() as t:
        qualite_donnees.DONNEES = acces.DOSSIER = t / "donnees"
        qualite_donnees.analyser_mois = lambda *a: {"vide": True}
        try:
            for mois, dossier, spread in (("2025_10", "s1", 1.0), ("2025_12", "s1", 77.0), ("2026_01", "s1", 77.0), ("2026_07", "scelle/s1", 99.0)):
                _poser(t, f"donnees/{dossier}/USTEC/{mois}.json", {**fiche, "spread_median": spread})
            r = qualite_donnees.controler("USTEC")
        finally:
            qualite_donnees.DONNEES, acces.DOSSIER, qualite_donnees.analyser_mois = sauve
    piege("A46 contrôle de qualité : le spread d'un mois scellé ou de contrôle n'entre dans aucune médiane publiée ; ses comptes restent",
          r["spread_source_median_par_an"] == {"2025": 1.0} and r["ticks_gardes"] == 400 and r["n_mois"] == 4,
          f"spreads médians par an : {r['spread_source_median_par_an']} (recherche 1, contrôle 77, scellé 99) ; ticks comptés {r['ticks_gardes']}")
    _a_prix_du_controle()
    _a_levier_interdit()


def _a_levier_interdit() -> None:
    """Les tirages du témoin gardent les tailles de la stratégie, sans plafond ; c'est la stratégie qui est jugée au levier de son indice."""
    tr, per = table(600, 42, wr=0.75, tp=4.0, sl=4.0, fraction=15.0)
    rng = np.random.default_rng(GRAINE)
    tirages = [_tirages_inventes(rng, mode, temoin.N_TIRAGES_MIN, lambda r, n: r.normal(-5.0, 1.0, n)) for mode in ("jour_et_sens", "jour_seul")]
    vus = {}
    for indice in ("USTEC", "HK50"):
        sc = score.calculer(tr, per, levier_max=score.levier_du_compte(indice))
        vus[indice] = temoin.juger(sc, *tirages)
    petite = tr.assign(fraction=9.0)
    vus["HK50, tailles permises"] = temoin.juger(score.calculer(petite, per, levier_max=score.levier_du_compte("HK50")), *tirages)
    piege("A49 témoin au hasard : un champion qui ne gagne qu'avec un levier interdit sur son indice (exposition 15 sur HK50, permis 10) ne bat aucun témoin ; aux tailles permises, si",
          vus["USTEC"]["bat_le_hasard"] is True and vus["HK50"]["bat_le_hasard"] is False and vus["HK50"]["p_valeur"] == 1.0 and vus["HK50, tailles permises"]["bat_le_hasard"] is True,
          " ; ".join(f"{k} : bat {x['bat_le_hasard']}, p {x['p_valeur']:.4f}" for k, x in vus.items()))


def _a_prix_du_controle() -> None:
    """Le contrôle de qualité n'ouvre pas les prix des mois de contrôle : dans ce mois fabriqué, les lire lève une erreur."""
    def mois_npz(f: Path, an: int, mois: int, lisible: bool) -> None:
        sec = np.arange(20, dtype=np.int64) * 86400 + calendar.timegm((an, mois, 1, 0, 0, 0))
        sec = (sec[:, None] + 3600 * 14 + np.arange(4000)).ravel()
        prix = np.full(sec.shape[0], 100.0) + np.sin(sec / 50.0)
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez(f, sec=sec, **{c: prix if lisible else np.array([object()] * 3, dtype=object) for c in ("bc", "ac")})
        f.with_suffix(".json").write_text(json.dumps({"ticks_bruts": 100, "ticks_gardes": 100, "secondes": 50}), encoding="utf-8")

    sauve = (qualite_donnees.DONNEES, acces.DOSSIER)
    with bac_a_sable() as t:
        qualite_donnees.DONNEES = acces.DOSSIER = t / "donnees"
        try:
            for an, mois, lisible in ((2025, 11, True), (2025, 12, False), (2026, 5, False)):
                mois_npz(t / f"donnees/s1/USTEC/{an}_{mois:02d}.npz", an, mois, lisible)
            r, dit = qualite_donnees.controler("USTEC"), ""
        except Exception as e:                                        # noqa: BLE001 — les prix ont été ouverts
            r, dit = {}, f"{type(e).__name__} : {e}"[:150]
        finally:
            qualite_donnees.DONNEES, acces.DOSSIER = sauve
    h = r.get("heure") or {}
    piege("A48 contrôle de qualité : les prix d'un mois de contrôle ne sont jamais ouverts, seulement l'heure de ses cotations ; le test d'heure ne porte que sur la recherche",
          h.get("mois_a_mesurer") == 1 and r.get("journees_de_seance_hors_scelle", 0) > 40, f"mois à mesurer : {h.get('mois_a_mesurer')} sur {r.get('n_mois')} ; "
          f"journées vues (horaires, trous) : {r.get('journees_de_seance_hors_scelle')} ; erreur : {dit or 'aucune'}")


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
          f"{100 * faux / n_sim:.1f} % de fausses alertes (niveau du juge {100 * stats.niveau_prudent(400):g} %, toléré 5 %)")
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
    _b_scalpeurs(np.random.default_rng(GRAINE + 101))
    with bac_a_sable():
        _b_entrees()
    _b_compteur(np.random.default_rng(GRAINE + 102))
    _b_departage(np.random.default_rng(GRAINE + 103))
    _b_pertes_rares(np.random.default_rng(GRAINE + 104))
    _b_petites_pertes(np.random.default_rng(GRAINE + 105))
    _b_etape_suivante(np.random.default_rng(GRAINE + 106))


def _liees(rng, tirer, forme: tuple, phi: float = 0.3) -> np.ndarray:
    """Journées liées entre elles (chaque journée garde `phi` de la veille), tirées par `tirer(forme)`, moyenne vraie nulle."""
    x = np.asarray(tirer((*forme[:-1], forme[-1] + 30)), dtype=np.float64)
    for t in range(1, x.shape[-1]):
        x[..., t] += phi * x[..., t - 1]
    return x[..., 30:]


def _student_simple(d: np.ndarray) -> float:
    """L'ancien test : Student sur des moyennes de blocs courts, sans aucune correction."""
    m = d.shape[0] // stats.longueur_bloc(d.shape[0])
    z = np.array([np.sqrt(x.shape[0]) * x.mean() for x in np.array_split(d, m)])
    s = z.std(ddof=1)
    return float(special.stdtr(m - 1, -np.sqrt(m) * z.mean() / s)) if s > 0 else 0.0


def _b_scalpeurs(rng) -> None:
    """Les lois qui trompaient le juge : petits gains et rares grosses pertes, journées liées ; seuils hors de portée."""
    lois = {"scalpeur 95 %": lambda f: _trades_jour(rng, f, 5, 0.95, 1.0, 19.0), "scalpeur 98 %": lambda f: _trades_jour(rng, f, 10, 0.98, 1.0, 49.0),
            "scalpeur 98 % à journées liées": lambda f: _liees(rng, lambda g: _trades_jour(rng, g, 10, 0.98, 1.0, 49.0), f)}
    n_etapes, n_tours, n_var, n_j = 200, 20, 8, 150
    zero, taux, anciens = np.zeros(n_j), {}, {}
    for nom, loi in lois.items():
        fausses = fausses_avant = 0
        for e in range(n_etapes):
            v = loi((n_tours, n_var, n_j)).astype(np.float64)
            choisis = v[np.arange(n_tours), v.mean(axis=2).argmax(axis=1)]
            fausses += any(stats.comparaison_appariee(d, zero, rang=k, variantes=n_var, graine=GRAINE + e * 100 + k, n_tirages_max=200_000)["au_dela_du_bruit"]
                           for k, d in enumerate(choisis, start=1))
            fausses_avant += any(stats.p_sidak(_student_simple(d), n_var) < stats.seuil_comparaison(k) for k, d in enumerate(choisis, start=1))
        taux[nom], anciens[nom] = fausses / n_etapes, fausses_avant / n_etapes
    marge = stats.NIVEAU_BRUIT + 2 * np.sqrt(stats.NIVEAU_BRUIT * (1 - stats.NIVEAU_BRUIT) / n_etapes)
    piege("B11 vingt tours de bruit pour un scalpeur (petits gains, rares grosses pertes, journées liées) : au plus 10 % des étapes voient un faux progrès",
          max(taux.values()) <= marge and min(anciens.values()) > marge,
          " ; ".join(f"{k} : {100 * taux[k]:.1f} % (Student par blocs sans correction : {100 * anciens[k]:.1f} %)" for k in taux) + f" ; limite {100 * marge:.1f} %")

    # borne basse sur peu de journées, les deux défauts réunis
    n_sim, taux = 5000, {}
    for n in (score.JOURS_MIN, 140):
        for nom, tirer in {"95 % de gagnants": lambda g: _trades_jour(rng, g, 5, 0.95, 1.0, 19.0), "98 % de gagnants": lambda g: _trades_jour(rng, g, 10, 0.98, 1.0, 49.0)}.items():
            x = np.ascontiguousarray(_liees(rng, tirer, (n_sim, n)))
            taux[f"{n} journées, {nom}"] = sum(stats.borne_basse(x[i], n_tirages=2000, graine=GRAINE + i) > 0 for i in range(n_sim)) / n_sim
    marge = 0.05 + 2 * np.sqrt(0.05 * 0.95 / n_sim)
    piege("B12 période courte, pertes rares ET journées liées : moins de 5 % de faux gains", max(taux.values()) <= marge and score.JOURS_MIN >= 100,
          " ; ".join(f"{k} : {100 * v:.1f} %" for k, v in taux.items()) + f" (limite {100 * marge:.1f} % avec la marge de mesure ; minimum {score.JOURS_MIN} journées)")

    # seuil plus petit que ce que le bootstrap peut chiffrer : la décision reste possible, et reste prudente
    bruit = rng.normal(0.0, 0.004, size=(200, 400))
    net = stats.comparaison_appariee(bruit[0] + 0.002, np.zeros(400), rang=60, variantes=1000, n_tirages_max=20_000)
    meilleur = bruit[int(bruit.mean(axis=1).argmax())]
    faux = stats.comparaison_appariee(meilleur, np.zeros(400), rang=60, variantes=1000, n_tirages_max=20_000)
    piege("B13 seuil hors de portée du bootstrap : un progrès énorme est encore accepté (et le résultat le dit), le bruit non",
          net["hors_de_portee"] and net["au_dela_du_bruit"] and "hors de portée" in net["methode"] and net["p_valeur"] < net["seuil_brut"]
          and faux["hors_de_portee"] and not faux["au_dela_du_bruit"],
          f"60e comparaison, 1 000 variantes, seuil {net['seuil_brut']:.1e} pour {net['n_tirages']} tirages : écart de 0,5 écart-type par jour → p "
          f"{net['p_valeur']:.1e}, accepté : {net['au_dela_du_bruit']} ; le meilleur de 200 bruits → p {faux['p_valeur']:.1e}, accepté : {faux['au_dela_du_bruit']}")


def _b_entrees() -> None:
    """Entrées mal formées des statistiques et du compteur : un refus avec sa raison, jamais un chiffre absurde."""
    x = np.random.default_rng(GRAINE + 104).normal(0.001, 0.01, size=200)
    cas = {"série constante": ([0.001] * 200, 10), "nombre d'essais absent": (x, None), "nombre d'essais nul": (x, 0), "nombre d'essais en texte": (x, "dix"),
           "nombre d'essais démesuré": (x, 10 ** 400),
           "série en texte": (["a"] * 50, 10), "valeur non finie": (np.r_[x, np.nan], 10)}
    res = {}
    for k, (serie, n) in cas.items():
        try:
            d = stats.sharpe_deflate(serie, n)
            res[k] = np.isnan(d["dsr"]) and bool(d.get("raison"))
        except Exception as e:                       # un plantage est un piège raté
            res[k] = f"PLANTAGE {type(e).__name__}"
    piege("B14 Sharpe d'une série constante, nombre d'essais absent : pas de chiffre, une raison, jamais un plantage",
          all(v is True for v in res.values()) and np.isnan(stats.sharpe([0.001] * 200)) and stats.sharpe_deflate(x, 10, "?", "?")["dsr"] >= 0, f"{res}")

    a, b = "a" * 64, "b" * 64
    etapes = {repr(e): leve(lambda e=e: essais.noter(e, "banc"), ValueError) and leve(lambda e=e: essais.enregistrer_comparaison(e, a, b), ValueError)
              for e in (0, 12, 99, -1, None, "trois", 2.5, True)}
    rien = not essais.JOURNAL.exists()
    tr, per = table(600, 71)
    hors = comparer.comparer(tr, tr.assign(frais_frac=1e-5), per, 12)["decision"]
    essais.noter(3, "banc", 24, jours=100)
    bon = essais.JOURNAL.read_text(encoding="utf-8")
    abimes = {}
    for nom, ligne in {"ligne coupée": bon.strip()[:-20], "liste au lieu d'un objet": "[1, 2]", "n en texte": bon.strip().replace('"n": 24', '"n": "24"'),
                       "genre inconnu": bon.strip().replace("variantes", "variante"),
                       "empreinte en liste": bon.strip().replace('"empreinte": null', '"empreinte": [1]'), "Sharpe de 400 chiffres": bon.strip().replace("[]", "[" + "9" * 400 + "]")}.items():
        essais.JOURNAL.write_text(bon + ligne + "\n", encoding="utf-8")
        avant = essais.JOURNAL.read_bytes()
        c = comparer.comparer(tr, tr.assign(frais_frac=1e-5), per, 3)
        abimes[nom] = (all(leve(f, essais.JournalAbime) for f in (essais.compte, lambda: essais.nombre_variantes(3), lambda: essais.noter(3, "banc"),
                                                                  lambda: essais.enregistrer_comparaison(3, a, b)))
                       and c["decision"] == "indeterminee" and "abîmé" in c["raison"] and essais.JOURNAL.read_bytes() == avant)
    piege("B15 étape hors de 1 à 11 refusée par le compteur ; journal des essais abîmé : aucun compte rendu, rien d'ajouté, comparaison indéterminée",
          all(etapes.values()) and rien and hors == "indeterminee" and all(abimes.values()),
          f"étapes refusées : {etapes} ; comparaison à l'étape 12 : {hors} ; journaux abîmés refusés : {abimes}")
    _b_ecriture(tr, per)


def _b_ecriture(tr: pd.DataFrame, per) -> None:
    """Ce que le compteur écrit, il sait le relire ; deux écrivains à la fois ; journal des boucles abîmé."""
    compteur_neuf()
    refus = {}
    for nom, k in {"jours -5": {"jours": -5}, "jours 0,5": {"jours": 0.5}, "jours infini": {"jours": INFINI}, "empreinte en liste": {"empreinte": [1]},
                   "n démesuré": {"n": 10 ** 400}, "n infini": {"n": INFINI}, "Sharpe en texte": {"sharpes": ["a"]}, "étape 99 au compte": None}.items():
        try:
            essais.noter(3, "banc", **k) if k is not None else essais.compte(99)
            refus[nom] = "ACCEPTÉ"
        except ValueError:
            refus[nom] = "refusé"
        except Exception as e:
            refus[nom] = f"PLANTAGE {type(e).__name__}"
    vide = not essais.JOURNAL.exists()
    compteur_neuf()
    try:
        essais.noter(3, "banc \u2028 au nom \x85 bizarre", 2)      # des fins de ligne pour Python, pas pour le journal
        essais.JOURNAL.write_bytes(essais.JOURNAL.read_bytes().rstrip(b"\n"))
        essais.noter(3, "banc", 5)
        relu = essais.compte(3)["n_essais"]
    except ValueError as e:
        relu = str(e)
    piege("B20 le compteur refuse d'écrire ce qu'il ne saurait pas relire (jours négatifs, empreinte en liste, nombre démesuré), et ne colle jamais deux lignes",
          set(refus.values()) == {"refusé"} and vide and relu == 7, f"{refus} ; journal resté vide : {vide} ; dernière ligne sans fin de ligne, puis un ajout : {relu} essais relus")

    compteur_neuf()
    code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); from outils import boucle, essais; "
            "essais.JOURNAL, boucle.JOURNAL = Path(sys.argv[2]), Path(sys.argv[3]); "
            "[print(essais.enregistrer_comparaison(3, f'c{sys.argv[4]}_{i}', 'champion')['rang']) for i in range(40)]")
    lances = [subprocess.Popen([sys.executable, "-c", code, str(RACINE), str(essais.JOURNAL), str(boucle.JOURNAL), str(k)], stdout=subprocess.PIPE, text=True)
              for k in range(4)]
    rangs = sorted(int(x) for p in lances for x in p.communicate()[0].split())
    piege("B21 quatre juges lancés en même temps : jamais deux comparaisons au même rang", rangs == list(range(1, 161)),
          f"{len(rangs)} comparaisons, {len(set(rangs))} rangs différents")

    boucle.JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    rendus = {}
    for ligne in ("{", "[1]", "5", '{"id": 1}', '{"id": 1, "etape": 30}', '{"id": "a", "etape": "x"}'):
        boucle.JOURNAL.write_text(ligne + "\n", encoding="utf-8")
        try:
            c = comparer.comparer(tr, tr.assign(frais_frac=1e-5), per, 3)
            rendus[ligne] = c["decision"] if "journal des boucles" in c["raison"] else c["raison"][:60]
        except Exception as e:
            rendus[ligne] = f"PLANTAGE {type(e).__name__}"
    boucle.JOURNAL.unlink()
    piege("B22 journal des boucles abîmé : comparaison indéterminée avec sa raison, jamais un plantage", set(rendus.values()) == {"indeterminee"}, f"{rendus}")


def _ordres_de(gains: np.ndarray, jours: np.ndarray) -> pd.DataFrame:
    """Une liste d'ordres propre dont le gain de chaque journée est `gains` (un trade par journée)."""
    n = gains.shape[0]
    pe = np.full(n, 20000.0)
    return pd.DataFrame({"t_entree": jours * 86400 + 15 * 3600, "t_sortie": jours * 86400 + 16 * 3600, "sens": 1, "prix_entree": pe,
                         "prix_sortie": pe * (1.0 + gains), "fraction": 1.0, "frais_frac": 0.0, "sl_initial": pe * 0.985, "sl_final": pe * 0.985,      # assez près pour que les pertes comptent en stops
                         "motif": "temps", "cout_spread_frac": 4e-5})


def _b_compteur(rng) -> None:
    """Un banc de bruit pur présenté plusieurs fois au vrai juge de la comparaison."""
    n_j, etapes = 300, 12
    jours = score._ouvrables(JOUR0, JOUR0 + 2 * n_j)[:n_j]
    per = (date_iso(jours[0]), date_iso(jours[-1] + 1))
    faux, vus = {}, {}
    for nom, n_var in {"200 variantes, un mauvais candidat puis le meilleur": 200, "1 000 variantes, un mauvais candidat puis le meilleur": 1000,
                       "200 variantes, les dix meilleures l'une après l'autre": 200}.items():
        faux[nom], vus[nom] = 0, set()
        for e in range(etapes):
            with bac_a_sable():
                v = rng.normal(0.0, 0.004, size=(n_var, n_j))
                champion = _ordres_de(rng.normal(0.0, 0.004, size=n_j), jours)
                essais.noter(3, "banc de bruit", n_var, jours=n_j)
                o = np.argsort(-v.mean(axis=1))
                accepte = False
                for i in (o[:10] if "dix" in nom else (o[n_var // 2], o[0])):
                    c = comparer.comparer(_ordres_de(v[i], jours), champion, per, 3)
                    accepte |= c["decision"] == "candidat"
                    vus[nom].add(c["comparaison"]["variantes_du_candidat"])
                faux[nom] += accepte
                compte = essais.compte(3)
                complet = compte["n_essais"] == n_var + compte["n_comparaisons"]
    piege("B16 banc de bruit présenté plusieurs fois : toutes ses variantes comptent à chaque comparaison, pas seulement à la première",
          sum(faux.values()) <= 4 and all(vus[k] == {1000 if "1 000" in k else 200} for k in vus) and complet,
          " ; ".join(f"{k} : {faux[k]}/{etapes} étapes avec un faux progrès, variantes comptées {sorted(vus[k])}" for k in faux)
          + " ; le total des essais compte le banc et chaque comparaison")

    with bac_a_sable():
        e = ["%064x" % i for i in range(9)]
        essais.noter(3, "banc", 20)
        essais.noter(3, "liste notée", 1, empreinte=e[1], genre="score")
        essais.noter(3, "liste notée", 1, empreinte=e[1], genre="score")          # la même liste : comptée une fois
        essais.noter(4, "banc d'une autre étape", 500)
        essais.couronner(3, e[1])                                                 # premier champion : rien n'a passé de seuil
        suite = [essais.enregistrer_comparaison(3, e[2], e[1])]
        essais.noter(3, "banc", 30)
        suite.append(essais.enregistrer_comparaison(3, e[3], e[1]))
        essais.couronner(3, e[3], par_departage=True)                             # au départage : pas de remise à zéro
        suite.append(essais.enregistrer_comparaison(3, e[4], e[3]))
        essais.inscrire_decision(3, e[4], e[3], "candidat")
        essais.couronner(3, e[4])                                                 # vraie hausse : le compte continue
        essais.noter(3, "banc", 7)
        suite.append(essais.enregistrer_comparaison(3, e[5], e[4]))
        suite.append(essais.enregistrer_comparaison(3, e[2], e[1]))               # déjà vue : rang et variantes d'origine
        rendu = [(x["rang"], x["variantes"]) for x in suite]
        n3, total = essais.nombre_variantes(3), essais.compte(3)["n_essais"]
    piege("B17 nombre de variantes : tous les bancs et toutes les listes notées de l'étape ; aucun couronnement ne le remet à zéro",
          rendu == [(1, 21), (2, 51), (3, 51), (4, 58), (1, 21)] and n3 == 62 and total == 62,
          f"(rang, variantes) : {rendu} ; variantes de l'étape {n3} ; total des essais {total}")

    (base, per_c), suites = table(600, 73, wr=0.55), {}
    autre, bonne, suivante = table(600, 74, wr=0.55)[0], table(600, 75, wr=0.85)[0], table(600, 76, wr=0.55)[0]
    for nom, (liste, depart) in {"perdante": (autre, True), "gagnante contre une liste jamais couronnée": (bonne, False), "gagnante": (bonne, True)}.items():
        with bac_a_sable():
            if depart:
                essais.couronner(3, score.empreinte_table(base))
            essais.noter(3, "banc", 1000)
            d1 = comparer.comparer(liste, base, per_c, 3)["decision"]
            essais.couronner(3, score.empreinte_table(liste))
            suites[nom] = (d1, comparer.comparer(suivante, liste, per_c, 3)["comparaison"]["variantes_du_candidat"], essais.compte(3)["n_essais"])
    piege("B23 couronner une liste, gagnante ou non, ne fait pas repartir le nombre de variantes de zéro",
          suites == {"perdante": ("champion", 1000, 1002), "gagnante contre une liste jamais couronnée": ("candidat", 1000, 1002), "gagnante": ("candidat", 1000, 1002)},
          f"(décision, variantes comptées ensuite, essais) : {suites}")

    # T201 : après une vraie hausse, les meilleures du banc de bruit déjà mesuré se présentent comme des idées neuves
    faux, n_etapes, couronnes = 0, 30, 0
    for _ in range(n_etapes):
        with bac_a_sable():
            v, h = rng.normal(0.0, 0.004, size=(1000, n_j)), rng.normal(0.0, 0.004, size=n_j)
            champion, petits = _ordres_de(h, jours), np.argsort(np.abs(h))       # un petit progrès, vrai et régulier : 80 petites pertes évitées, 10 petits gains perdus
            mieux = champion.drop(index=np.r_[petits[h[petits] < 0][:80], petits[h[petits] > 0][20:30]]).reset_index(drop=True)
            essais.couronner(3, score.empreinte_table(champion))
            essais.noter(3, "banc de bruit", 1000, jours=n_j)
            couronnes += comparer.comparer(mieux, champion, per, 3)["decision"] == "candidat"
            essais.couronner(3, score.empreinte_table(mieux))
            faux += any(comparer.comparer(_ordres_de(v[i], jours), mieux, per, 3)["decision"] == "candidat" for i in np.argsort(-v.mean(axis=1))[:3])
    piege("B24 après un vrai progrès, les trois meilleures du banc de 1 000 variantes de bruit déjà mesuré ne passent pas pour des progrès neufs", couronnes == n_etapes and faux <= 3,
          f"{faux}/{n_etapes} étapes avec un faux progrès après le couronnement ({couronnes} vrais progrès couronnés)")


def _scalpeur(rng, n_j: int, p: float, lie: float = 0.0, gain: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """(petits gains, pertes) de chaque journée, en part du capital : 10 trades par jour en moyenne, `p` de gagnants, sans avantage si
    `gain` est nul (1 = un petit gain de plus par jour) ; `lie` : lien d'une journée à la suivante dans la chance de perdre."""
    g, k = 1e-5, rng.poisson(10, size=n_j)
    etat, chance = rng.normal(size=n_j), np.empty(n_j)
    for t in range(1, n_j):
        etat[t] = lie * etat[t - 1] + np.sqrt(1 - lie ** 2) * etat[t]
    chance = (1 - p) * np.exp(etat * (lie > 0) - 0.5 * (lie > 0))               # moyenne 1 − p, par grappes si `lie`
    perdus = rng.binomial(k, np.minimum(1.0, chance))
    return g * (k - perdus + gain), g * perdus * p / (1 - p)


def _ordres_scalpeur(gains: np.ndarray, pertes: np.ndarray, jours: np.ndarray, stop: float, heure: int = 15) -> pd.DataFrame:
    """Un trade gagnant et, les journées de pertes, un trade perdant par journée."""
    morceaux = []
    for x, h in ((gains, heure), (-pertes, heure + 1)):
        garde = x != 0
        pe = np.full(int(garde.sum()), 20000.0)
        morceaux.append(pd.DataFrame({"t_entree": jours[garde] * 86400 + h * 3600, "t_sortie": jours[garde] * 86400 + h * 3600 + 1800, "sens": 1, "prix_entree": pe,
                                      "prix_sortie": pe * (1 + x[garde]), "fraction": 1.0, "frais_frac": 0.0, "sl_initial": pe * (1 - stop), "sl_final": pe * (1 - stop),
                                      "motif": "temps", "cout_spread_frac": 1e-6}))
    return pd.concat(morceaux, ignore_index=True).sort_values("t_entree", kind="stable").reset_index(drop=True)


def _b_pertes_rares(rng) -> None:
    """T202 : quand presque aucune perte n'a été vue, le risque est inconnu : la comparaison ne tranche pas."""
    def monde(n_j: int, p: float, lie: float, ajoute: bool, tours: int, nv: int, gain: float = 0.0) -> list[dict]:
        """Une étape au vrai juge : à chaque tour, la meilleure de `nv` variantes. `ajoute` : le scalpeur s'ajoute à un champion ordinaire."""
        jours = score._ouvrables(JOUR0, JOUR0 + 2 * n_j)[:n_j]
        per, stop = (date_iso(jours[0]), date_iso(jours[-1] + 1)), 1e-5 * p / (1 - p)
        h = rng.normal(0.0, 4e-4, size=n_j)
        fond = _ordres_scalpeur(np.maximum(h, 0), np.maximum(-h, 0), jours, stop)
        champion = fond if ajoute else _ordres_scalpeur(np.full(n_j, 1e-9), np.where(np.arange(n_j) % 5 == 0, 5e-9, 0), jours, 1e-6)       # presque rien, avec des pertes vues
        rendus = []
        with bac_a_sable():
            essais.noter(3, "banc de bruit", nv, jours=n_j)
            for _ in range(tours):
                g, q = max((_scalpeur(rng, n_j, p, lie, gain) for _ in range(nv)), key=lambda x: float((x[0] - x[1]).sum()))
                x = _ordres_scalpeur(g, q, jours, stop, heure=18)
                rendus.append(comparer.comparer(pd.concat([fond, x], ignore_index=True).sort_values("t_entree", kind="stable").reset_index(drop=True) if ajoute else x,
                                                champion, per, 3))
                if rendus[-1]["decision"] == "candidat":
                    break
        return rendus

    faux, n_etapes = {}, 12
    for nom, a in {"99,5 % de gagnants, 100 journées": (100, 0.995, 0.0, False), "99,5 %, 100 journées, pertes en grappes": (100, 0.995, 0.5, False),
                   "99,5 % ajouté à un champion ordinaire, 100 journées": (100, 0.995, 0.0, True), "99 %, 150 journées": (150, 0.99, 0.3, False)}.items():
        faux[nom] = sum(monde(*a, 6, 8)[-1]["decision"] == "candidat" for _ in range(n_etapes))
    seul = monde(100, 0.9995, 0.0, False, 1, 1)[0]
    vrais = [monde(300, 0.99, 0.0, False, 1, 1, gain=8.0)[0] for _ in range(10)]
    vus = sum(x["decision"] == "candidat" for x in vrais)
    piege("B25 pertes rares (scalpeur à 99 % et 99,5 % de gagnants) : au plus 10 % des étapes de bruit voient un faux progrès ; sans perte vue, « indéterminée » avec sa raison ; "
          "un vrai avantage passe quand les pertes ont été vues", sum(faux.values()) <= 4 and max(faux.values()) <= 2 and seul["decision"] == "indeterminee"
          and "pertes trop rares" in seul["raison"] and "comparaison" in seul and vus >= 8,
          " ; ".join(f"{k} : {x}/{n_etapes}" for k, x in faux.items()) + f" ; presque jamais de perte : « {seul['decision']} » ({seul['raison'][:90]}) ; vrai avantage sur 300 journées : {vus}/10")


def _b_petites_pertes(rng) -> None:
    """T202, suite : beaucoup de petites pertes et, très rarement, un stop entier. Les journées de pertes ne manquent pas, mais le
    vrai risque n'a pas été vu. Listes réelles, un ordre par trade, dix par jour."""
    g = 2e-5

    def liste(jours, x, stop: float, sigma: float = 1.0) -> pd.DataFrame:
        n, r = x.size, (x * g * sigma).ravel()
        t, pe = np.repeat(jours, 10) * 86400 + 13 * 3600 + np.tile(np.arange(10), len(jours)) * 1800, np.full(n, 20000.0)
        return pd.DataFrame({"t_entree": t, "t_sortie": t + 600, "sens": 1, "prix_entree": pe, "prix_sortie": pe * (1 + r), "fraction": 1.0, "frais_frac": 0.0,
                             "sl_initial": pe * (1 - stop), "sl_final": pe * (1 - stop), "motif": "temps", "cout_spread_frac": 1e-6})

    def monde(n_j: int, petites: float, stops: float, tours: int, nv: int, gain: float = 0.0) -> list[dict]:
        """Une étape au vrai juge : à chaque tour, la meilleure de `nv` variantes d'espérance `gain` (en petits gains par trade)."""
        jours, ampleur = score._ouvrables(JOUR0, JOUR0 + 2 * n_j)[:n_j], ((1 - petites - stops) - petites) / stops
        per, rendus = (date_iso(jours[0]), date_iso(jours[-1] + 1)), []

        def tirer():
            u = rng.random((n_j, 10))
            return np.where(u < stops, -ampleur, np.where(u < stops + petites, -1.0, 1.0)) + gain
        champion = liste(jours, np.where(rng.random((n_j, 10)) < 0.5, 1.0, -1.0), g / 50, 1 / 50)          # presque rien, avec des pertes vues
        with bac_a_sable():
            essais.noter(3, "banc de bruit", nv, jours=n_j)
            for _ in range(tours):
                x = max((tirer() for _ in range(nv)), key=lambda x_: float(x_.sum()))
                rendus.append(comparer.comparer(liste(jours, x, ampleur * g), champion, per, 3))
                if rendus[-1]["decision"] == "candidat":
                    break
        return rendus
    n_etapes, faux, raisons = 10, {}, []
    for nom, a in {"29,8 % de petites pertes, 0,2 % de stops, 100 journées": (100, 0.298, 0.002), "idem, 150 journées": (150, 0.298, 0.002),
                   "44,9 % de petites pertes, 0,11 % de stops, 150 journées": (150, 0.449, 0.0011)}.items():
        mondes = [monde(*a, 4, 8) for _ in range(n_etapes)]
        faux[nom] = sum(m[-1]["decision"] == "candidat" for m in mondes)
        raisons += [r["raison"] for m in mondes for r in m if r["decision"] == "indeterminee"]
    base, per_t = table(600, 61, wr=0.6)
    with bac_a_sable():                                                # la même stratégie en un peu plus gros : c'est le surplus de taille qui compte, pas l'ordre entier
        plus_gros = comparer.comparer(base.assign(fraction=1.05), base, per_t, 3)["decision"]
    vus = sum(monde(300, 0.40, 0.02, 1, 1, gain=0.2)[0]["decision"] == "candidat" for _ in range(10))
    piege("B26 beaucoup de petites pertes ne remplacent pas le stop entier qu'on n'a pas vu : au plus 10 % des étapes de bruit voient un faux progrès ; "
          "un vrai avantage dont les stops ont été vus passe", sum(faux.values()) <= 3 and max(faux.values()) <= 1 and any("stop(s) entier(s)" in r for r in raisons) and vus >= 9 and plus_gros == "candidat",
          " ; ".join(f"{k} : {x}/{n_etapes}" for k, x in faux.items()) + f" ; vrai avantage, 2 % de stops, 300 journées : {vus}/10 ; tailles + 5 % : {plus_gros}")


def _b_etape_suivante(rng) -> None:
    """D078 : une liste déjà inscrite à une étape antérieure garde le compte de cette étape quand on la représente ; une idée neuve non."""
    n_j, n_var, n_etapes = 300, 1000, 40
    jours = score._ouvrables(JOUR0, JOUR0 + 2 * n_j)[:n_j]
    per = (date_iso(jours[0]), date_iso(jours[-1] + 1))
    faux, couronnes, comptes, neuves = 0, 0, set(), set()
    for _ in range(n_etapes):
        with bac_a_sable():
            v, h = rng.normal(0.0, 0.004, size=(n_var, n_j)), rng.normal(0.0, 0.004, size=n_j)
            champion, petits = _ordres_de(h, jours), np.argsort(np.abs(h))
            mieux = champion.drop(index=np.r_[petits[h[petits] < 0][:80], petits[h[petits] > 0][20:30]]).reset_index(drop=True)      # le vrai progrès de B24
            essais.noter(3, "banc de bruit", n_var, sharpes=[stats.sharpe(np.log1p(x)) for x in v], jours=n_j)
            for e in (3, 4):                                             # le champion de l'étape 3 est gardé à l'étape 4
                essais.couronner(e, score.empreinte_table(champion))
            suivantes = [comparer.comparer(_ordres_de(v[i], jours), champion, per, 4) for i in np.argsort(-v.mean(axis=1))[1:4]]
            neuf = comparer.comparer(mieux, champion, per, 4)
            faux += any(c["decision"] == "candidat" for c in suivantes)
            couronnes += neuf["decision"] == "candidat"
            comptes.add(tuple(c["comparaison"]["variantes_du_candidat"] for c in suivantes))
            neuves.add((neuf["comparaison"]["rang_dans_l_etape"], neuf["comparaison"]["variantes_du_candidat"]))

    e = ["%064x" % i for i in range(20)]
    with bac_a_sable():
        essais.noter(2, "liste notée", 1, empreinte=e[1], genre="score")
        essais.noter(2, "banc", 500)
        essais.noter(3, "banc avec ses Sharpe", 20, sharpes=[0.01 * i for i in range(20)], jours=300)
        essais.noter(3, "banc avec une empreinte", 30, empreinte=e[2])
        essais.noter(3, "liste notée", 1, sharpes=0.055, jours=300, empreinte=e[1], genre="score")
        essais.enregistrer_comparaison(3, e[3], e[0], sharpe=0.077, jours=300)
        essais.noter(4, "banc", 7)
        cas = {"neuve": (e[4], 0.0333, 300, (1, 7)), "Sharpe d'un banc": (e[5], 0.02 + 1e-13, 300, (3, 58)), "notée à deux étapes": (e[1], 0.5, 200, (4, 559)),
               "empreinte d'un banc": (e[2], 0.6, 300, (5, 58)), "déjà comparée": (e[3], 0.7, 300, (6, 58)), "à peine réécrite": (e[6], 0.077 + 5e-7, 300, (7, 58)),
               "voisine d'un banc, neuve": (e[7], 0.03 + 1e-8, 300, (7, 7)), "autre période, neuve": (e[8], 0.02, 299, (8, 7)), "neuve à la fin": (e[9], 0.0444, 300, (9, 7))}
        rendus = {}
        for nom, (candidat, sharpe, duree, _) in cas.items():
            x = essais.enregistrer_comparaison(4, candidat, e[0], sharpe=sharpe, jours=duree)
            rendus[nom] = (x["rang"], x["variantes"])
        encore = essais.enregistrer_comparaison(4, e[1], e[0], sharpe=0.5, jours=200)
        traces = {x["empreinte"]: tuple(x.get(k) for k in ("etapes_d_origine", "variantes_d_origine", "comparaisons_d_origine"))
                  for x in essais.lire() if x["genre"] == "comparaison" and x["etape"] == 4}
        origines = {str(x["origine"]) for x in essais.lire() if x["genre"] == "comparaison"}
        texte = essais.JOURNAL.read_text(encoding="utf-8")
        abimes = []
        for mauvais in ({"etapes_d_origine": [4]}, {"etapes_d_origine": "3"}, {"etapes_d_origine": [3], "variantes_d_origine": 51, "comparaisons_d_origine": 99},
                        {"comparaisons_d_origine": "x"}):
            derniere = {**json.loads(texte.splitlines()[-1]), **mauvais}
            essais.JOURNAL.write_text(texte + json.dumps(derniere) + "\n", encoding="utf-8")
            abimes.append(leve(essais.lire, essais.JournalAbime))
    # la trace d'une liste déjà reconnue est suivie : banc à l'étape 2, jugée à l'étape 3 (ou 4), puis représentée sur une autre période ou réécrite
    with bac_a_sable():
        essais.noter(2, "banc avec ses Sharpe", 40, sharpes=[0.01 * i for i in range(40)], jours=300)
        for i, genre in ((1, "comparaison"), (2, "score"), (3, "comparaison")):
            if genre == "score":
                essais.noter(3, "liste notée", 1, sharpes=0.01 * i, jours=300, empreinte=e[i], genre="score")
            else:
                essais.enregistrer_comparaison(3, e[i], e[0], sharpe=0.01 * i, jours=300)
        essais.enregistrer_comparaison(4, e[5], e[0], sharpe=0.05, jours=300)
        essais.noter(4, "note sans empreinte", 1, sharpes=0.0777, jours=300, genre="score")
        suite = {"comparée puis rejugée": (e[1], e[0], 0.2, 301, (4, 42)), "notée puis rejugée": (e[2], e[0], 0.2001, 301, (5, 42)),
                 "réécrite une fois": (e[6], e[0], 0.03 + 8e-7, 300, (6, 42)), "réécrite deux fois": (e[7], e[0], 0.03 + 1.6e-6, 300, (7, 42)),
                 "rejugée dans la même étape": (e[5], e[9], 0.3, 301, (6, 41)), "neuve": (e[8], e[0], 0.0333, 301, (7, 1)),
                 "égale à une note sans empreinte, neuve": (e[10], e[0], 0.0777, 300, (8, 1))}
        suivies = {}
        for nom, (candidat, contre, sharpe, duree, _) in suite.items():
            x = essais.enregistrer_comparaison(4, candidat, contre, sharpe=sharpe, jours=duree)
            suivies[nom] = (x["rang"], x["variantes"])
    justes = {**{k: rendus[k] == cas[k][3] for k in cas}, **{k: suivies[k] == suite[k][4] for k in suite}}
    piege("B27 les suivantes d'un banc de 1 000 variantes de bruit, présentées à l'étape d'après, gardent le compte de leur étape ; une idée neuve n'en paie rien et le vrai progrès passe",
          faux <= 3 and couronnes == n_etapes and comptes == {(n_var,) * 3} and neuves == {(4, 1)} and all(justes.values()) and all(abimes) and origines == {"outils/comparer.py"}
          and (encore["rang"], encore["variantes"], encore["deja_vue"]) == (*cas["notée à deux étapes"][3], True)
          and traces[e[5]] == ([3], 51, 1) and traces[e[1]] == ([2, 3], 552, 1) and traces[e[4]] == traces[e[9]] == (None, None, None),
          f"{faux}/{n_etapes} étapes couronnent une suivante du banc, variantes comptées {sorted(comptes)[:3]} ; vrai progrès neuf couronné {couronnes}/{n_etapes}, "
          f"(rang, variantes) {sorted(neuves)} ; (rang, variantes) selon la reconnaissance : {rendus} ; trace suivie : {suivies} ; traces abîmées refusées : {abimes} ; origine des lignes : {sorted(origines)}")


def _b_departage(rng) -> None:
    """Quarante tours de bruit : à chaque tour, des trades gagnants en plus qui ne rapportent rien en moyenne."""
    base, per = table(480, 72, wr=0.55)
    jours = np.unique(base["t_entree"].to_numpy() // 86400)
    n = jours.shape[0]
    chaines = []
    for _ in range(1):                                       # une chaîne : chaque tour tire jusqu'à deux millions de moyennes
        with bac_a_sable():
            champion = reference = base
            depart = officiel = score.calculer(base, per)["score"]
            departages = hausses = 0
            for tour in range(40):
                gagne = rng.random(n) < 0.9
                pe = np.full(n, 20000.0)
                te = jours * 86400 + 17 * 3600 + tour * 240
                ajout = pd.DataFrame({"groupe": 10 ** 6 * (tour + 1) + np.arange(n), "t_entree": te, "t_sortie": te + 120, "sens": 1, "prix_entree": pe,
                                      "prix_sortie": pe + np.where(gagne, 2.0, -18.0), "fraction": 1.0, "frais_frac": 0.0, "sl_initial": pe - 18.0,
                                      "sl_final": pe - 18.0, "tp": pe + 2.0, "ouvert_fin": False, "motif": "objectif", "cout_spread_frac": 4e-5})
                candidat = pd.concat([champion, ajout], ignore_index=True).sort_values("t_entree", kind="stable").reset_index(drop=True)
                r = comparer.comparer(candidat, champion, per, 3, tr_reference=reference)
                if r["decision"] != "candidat":
                    continue
                officiel = r.get("score_officiel", r["candidat"]["score"])
                champion = candidat
                departages += r["par_departage"]
                hausses += not r["par_departage"]
                reference = reference if r["par_departage"] else candidat
            chaines.append({"départages": departages, "hausses": hausses, "départ": round(depart, 2), "officiel": round(officiel, 2),
                            "mesuré": round(score.calculer(champion, per)["score"], 2)})
    piege("B18 quarante tours de bruit avec des gagnants en plus : les victoires au départage ne font pas monter le score officiel",
          all(c["départages"] >= 1 and c["hausses"] == 0 and c["officiel"] == c["départ"] for c in chaines) and any(c["mesuré"] > c["départ"] for c in chaines),
          f"par chaîne : {chaines}")

    # les quatre conditions du départage, puis une vraie hausse contre un champion venu d'un départage
    with bac_a_sable():
        s_base = score.calculer(base, per, detail=True)
        fastes = np.argsort(-s_base["_gains"], kind="stable")[:n // 10]           # les 12 meilleures journées de départ

        def plus(tr, par_jour: int, gain: float, perte: float, jours_perte, heure: int) -> pd.DataFrame:
            """`par_jour` petits trades de plus chaque jour : +gain, sauf −perte au premier trade des journées `jours_perte`."""
            j = np.repeat(jours, par_jour)
            r_ = np.tile(np.arange(par_jour), n)
            perd = (r_ == 0) & np.isin(np.repeat(np.arange(n), par_jour), jours_perte)
            pe = np.full(j.shape[0], 20000.0)
            te = j * 86400 + heure * 3600 + r_ * 600
            x = pd.DataFrame({"groupe": 10 ** 7 * heure + np.arange(j.shape[0]), "t_entree": te, "t_sortie": te + 300, "sens": 1, "prix_entree": pe,
                              "prix_sortie": pe + np.where(perd, -perte, gain), "fraction": 1.0, "frais_frac": 0.0, "sl_initial": pe - perte,
                              "sl_final": pe - perte, "tp": pe + gain, "ouvert_fin": False, "motif": "objectif", "cout_spread_frac": 4e-5})
            return pd.concat([tr, x], ignore_index=True).sort_values("t_entree", kind="stable").reset_index(drop=True)

        egal = plus(base, 3, 2.0, 45.0, fastes, 17)                               # +3 gagnants par jour, gain moyen à peine plus haut
        d = comparer.comparer(egal, base, per, 3)
        s0, s1 = d["score_officiel_avant"], d["candidat"]["score"]
        bas = comparer.comparer(egal, base, per, 3, score_officiel=s1 + 0.5)       # sous le score officiel : refusé
        hausse_t = plus(egal, 3, 4.0, 4.0, [], 19)                            # +12 points par jour : une vraie hausse
        h = comparer.comparer(hausse_t, egal, per, 3, tr_reference=base)
        attendu = s0 + h["candidat"]["score"] - s1 if s1 > s0 else h["candidat"]["score"]
        sans = comparer.comparer(egal, base, per, 3, score_officiel=float("nan"))
        piege("B19 départage : accordé seulement à score indécis, avec plus de gagnants au-delà du bruit et pas sous le score officiel, qui ne bouge pas",
              d["decision"] == "candidat" and d["par_departage"] and d["score_officiel"] == s0 and not d["comparaison"]["au_dela_du_bruit"]
              and d["departage"]["seuil"] == d["comparaison"]["seuil"] and bas["decision"] == "champion"
              and h["decision"] == "candidat" and not h["par_departage"] and abs(h["score_officiel"] - attendu) < 1e-9 and sans["decision"] == "indeterminee",
              f"départage : score mesuré {s0:.2f} → {s1:.2f}, officiel {d['score_officiel']:.2f} ; sous l'officiel : {bas['decision']} ; vraie hausse ensuite : "
              f"mesuré {h['candidat']['score']:.2f}, officiel {h['score_officiel']:.2f} (seul l'écart mesuré avec le champion s'ajoute)")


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
    # D112 : les deux moteurs refusent de la même façon une heure limite vide et un prix ou un coût non fini
    def refuse_partout(limite=float(T0 + 40), change: dict | None = None, ordres_: dict | None = None) -> bool:
        """Les deux moteurs lèvent-ils une erreur claire pour cette heure limite, sur ce marché ?"""
        m_, o_ = {**plat, **(change or {})}, {**ordre, "t_limite": limite, **(ordres_ or {})}
        with warnings.catch_warnings():
            warnings.simplefilter("error", RuntimeWarning)            # un simple avertissement de conversion n'est pas un refus
            try:
                rapide = leve(lambda: moteur.simuler(m_, o_), KeyError, ValueError)
                return rapide and (leve(lambda: moteur_ticks.simuler_ticks(m_["sec"] * 1000, m_["mc"], m_["demi"], o_), KeyError, ValueError) or bool(change and not {"mc", "demi"} & set(change)))
            except Exception:                                         # noqa: BLE001 — un plantage n'est pas un refus clair
                return False

    def troue(cle: str, x: float) -> dict:
        return {cle: np.where(np.arange(50) == 20, x, np.asarray(plat[cle], dtype=np.float64))}

    refus |= {f"heure limite {nom}": refuse_partout(limite=x) for nom, x in
              (("None", None), ("[None]", np.array([None])), ("NaN", np.array([np.nan])), ("infinie", np.array([INFINI])))}
    refus |= {"heure limite 1e300": refuse_partout(limite=np.array([1e300]))}
    refus |= {f"ordre, {cle} {nom}": refuse_partout(ordres_={cle: np.array([x])}) for cle, nom, x in
              (("t_dec", "NaN", np.nan), ("t_dec", "infini", INFINI), ("sens", "NaN", np.nan), ("tp", "NaN", np.nan), ("sl", "NaN", np.nan),
               ("duree_max", "NaN", np.nan), ("duree_max", "1e300", 1e300), ("duree_max", "10^17 s", 10 ** 17))}
    refus |= {f"{cle} {nom}": refuse_partout(change=troue(cle, x)) for cle in ("mo", "mh", "ml", "mc", "n", "demi") for nom, x in (("NaN", np.nan), ("infini", INFINI))}
    joue = not refuse_partout() and not refuse_partout(ordres_={"tp": np.array([INFINI]), "t_dec": np.array([float(T0)])}) and not leve(lambda: moteur.simuler(plat, {**ordre, "t_limite": np.array([T0 + 40])}), Exception)
    etats = [int(f({**ordre, "t_limite": x}, sans_limite=True)["etat"][0]) for x in (None, *([np.array([np.nan])] if all(refus.values()) else []))
             for f in (lambda *a, **k: moteur.simuler(plat, *a, **k), lambda *a, **k: moteur_ticks.simuler_ticks(*au_tick, *a, **k))]
    permis = not leve(lambda: moteur_ticks.simuler_ticks(*au_tick, ordre, sans_limite=True), Exception) and etats == [moteur.OUVERT] * 4
    piege("C12 marché sans glissement, sans nombre de ticks ou sans spread, prix ou spread vide ou infini, ordres sans heure limite ou à l'heure limite vide (moteur rapide "
          "et moteur au tick) : erreur", all(refus.values()) and permis and joue,
          f"{sum(refus.values())}/{len(refus)} refusés, acceptés à tort : {[k for k, x in refus.items() if not x] or 'aucun'} ; le bon ordre est joué : {joue} ; "
          f"sans_limite=True : {'accepté' if permis else 'REFUSÉ'} par les deux moteurs")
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
    ok = lim["admis"](o["duree_max"]) & np.isin(jour_de_seance(o["t_dec"]), score.journees(periode)) & (o["t_dec"] > m["sec"][0] + 3600) \
        & (o["t_dec"] + o["duree_max"] + 600 < m["sec"][-1])                  # échéance observée dans les données lues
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
    return {k: v[pris] for k, v in o.items()}, moteur.vers_table(res, o, fraction=fraction, selection=pris, sec=m["sec"])


def _ordres_des_temoins(m: dict, op: dict, periode, jours: np.ndarray, pm: dict, n_tirages: int = 10) -> list[float]:
    """Ordres exécutés en moyenne par les deux témoins. Leurs positions peuvent se chevaucher, et le juge réunit alors plusieurs
    ordres en un seul trade : on compte les ordres reçus par le juge du score, pas les trades."""
    moyennes, vrai = [], score.calculer
    for i, mode in enumerate(("jour_et_sens", "jour_seul")):
        vus = []

        def compter(tab, *a, **k):
            vus.append(len(tab))
            return vrai(tab, *a, **k)

        score.calculer = compter
        try:
            temoin.tirer(m, op, jours, mode=mode, graine=GRAINE + i, fraction=1.0, parametres_moteur=pm, periode=periode, n_tirages=n_tirages)
        finally:
            score.calculer = vrai
        moyennes.append(float(np.mean(vus)) if len(vus) == n_tirages else 0.0)
    return moyennes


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


def gen_horaire(decalage: int, par: str = "prix"):
    """Suit la dernière minute terminée (par="calendrier" : achète toujours) là où le laboratoire admet un ordre, et, si
    `decalage` > 0, inverse son sens quand la source ne cotera plus d'habitude à cette minute dans `decalage` journées."""
    def f(m: dict) -> dict:
        d = gen_momentum(m)
        if par == "calendrier":
            t = barres.bougies_m1(m)["t"]
            t = t[t // 60 % 7 == 0]
            d = {"t_dec": t, "sens": np.ones(t.shape[0], dtype=np.int64)}
        ok = marche.limites(m, d["t_dec"])["admis"](900)
        d = {k: x[ok] for k, x in d.items()}
        if decalage:
            j = jour_de_seance(d["t_dec"])
            k = np.searchsorted(m["hab_jour"], j) + decalage
            minute = (d["t_dec"] - debut_journee(j)) // 60
            lisible = k < m["hab_jour"].shape[0]
            fin = np.where(lisible, m["hab_fin"][np.where(lisible, k, 0), minute] - debut_journee(j + decalage), 0)
            d["sens"] = np.where(fin > 16 * 3600, d["sens"], -d["sens"])
        return d
    return f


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


def _marche_qui_monte(n_jours: int = 140, graine: int = 11) -> tuple[dict, np.ndarray]:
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
    o_2, tab_2 = {k: v[pris] for k, v in tout.items()}, moteur.vers_table(res, tout, selection=pris, sec=m["sec"])
    r_21, r_22 = juge(o_2, tab_2, max_positions=1), juge(o_2, tab_2, max_positions=2)
    n_h = o_h["t_dec"].shape[0]
    o_m = {k: np.repeat(v, 2) for k, v in o_h.items()}
    o_m["duree_max"][1::2] = 120                                                  # le second morceau sort plus tôt
    moitie = np.full(2 * n_h, 0.5)
    tab_m = moteur.vers_table(moteur.simuler(m, o_m, **pm), o_m, fraction=moitie, groupe=np.repeat(np.arange(n_h), 2), sec=m["sec"])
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
    r_p = juge(o_p, moteur.vers_table(moteur.simuler(m, o_p, **pm), o_p, sec=m["sec"]))
    r_s = juge(o_h | {"t_limite": o_h["t_limite"] - 1}, tab_h)
    piege("D39 rejeu au tick : une heure limite plus tôt que celle du laboratoire qui change la liste est un refus qui la nomme ; si elle ne change "
          "aucun ordre, la liste honnête est reconnue",
          dit(r_p, f"{n_h} heures limites", "plus tôt", "duree_max") and r_s["memes_ordres_que_le_champion"] is True and r_s.get("limites_plus_tot") == n_h
          and all("score" in x for x in r_s["raisons"]),
          f"sortie forcée 90 s après la décision : {r_p['raisons'][:1]} ; limite avancée d'une seconde sans effet : {r_s['raisons']}")

    # ordre en deux paliers (deux objectifs) : les deux morceaux sortis ensemble ne diffèrent que par l'objectif
    o_d = {k: np.repeat(v, 2) for k, v in o_h.items()}
    o_d["tp"][1::2] *= 1.7
    tab_d = moteur.vers_table(moteur.simuler(m, o_d, **pm), o_d, fraction=moitie, groupe=np.repeat(np.arange(n_h), 2), sec=m["sec"])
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
    tab = moteur.vers_table(res, o, sec=m["sec"])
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

    # la même semaine, une position à la fois : une liste ordinaire dont un ordre est piégé par l'arrêt du vendredi saint
    hasard = _ordres_hasard(m, 1500, 1.0, 1.0, 600, 91, per)
    u = 2.0 * m["demi"][np.searchsorted(m["sec"], hasard["t_dec"])]
    hasard["tp"], hasard["sl"] = 6.0 * u, 6.0 * u
    piege_ = {k: v[2:3] for k, v in o.items()}                                                            # 9:06, achat, niveaux hors d'atteinte
    tout = {k: np.concatenate([hasard[k][np.abs(hasard["t_dec"] - t[0]) > 1200], piege_[k]]) for k in hasard}
    tout = {k: v[np.argsort(tout["t_dec"], kind="stable")] for k, v in tout.items()}
    o_s, tab_s = _liste(m, tout, pm)
    marque = tab_s["silence"].to_numpy() if "silence" in tab_s else np.zeros(len(tab_s), bool)
    en_trop = marque.copy()
    en_trop[np.flatnonzero(~marque)[:3]] = True
    r_h, tick_h = rejouer_ticks.juger(SYMBOLE, per, o_s, np.ones(len(tab_s)), tab_s)
    faux = {"ordre piégé non marqué": (tab_s.assign(silence=False), "0 ordres marqués", f"{int(marque.sum())} ordres non marqués"),
            "colonne retirée": (tab_s.drop(columns=["silence"], errors="ignore"), "0 ordres marqués", f"{int(marque.sum())} ordres non marqués"),
            "marque vide": (tab_s.assign(silence=np.where(marque, None, False)), "0 ordres marqués", f"{int(marque.sum())} ordres non marqués"),
            "trois ordres ordinaires marqués": (tab_s.assign(silence=en_trop), "3 ordres marqués", "0 ordres non marqués"),
            "tout est marqué": (tab_s.assign(silence=True), f"{int((~marque).sum())} ordres marqués", "0 ordres non marqués")}
    vus = {}
    for nom, (x, *mots) in faux.items():
        r_x = rejouer_ticks.juger(SYMBOLE, per, o_s, np.ones(len(tab_s)), x)[0]
        vus[nom] = r_x["memes_ordres_que_le_champion"] is False and r_x["tient_au_tick"] is False \
            and any("marques « silence » fausses" in y and all(k in y for k in mots) for y in r_x["raisons"])
    ici = r_h["silences_imprevus_traverses"]
    piege("D43 rejeu au tick : les marques « silence » de la liste du champion sont comparées à celles du juge ; marque effacée, vide, retirée ou "
          "ajoutée : refus qui le dit ; la liste honnête, avec son ordre piégé jusqu'à la séance suivante, est reconnue et n'est accusée de rien",
          all(vus.values()) and 1 <= int(marque.sum()) <= 3 and r_h["memes_ordres_que_le_champion"] is True
          and all("score" in x and "interdit" not in x and "perte laissée" not in x for x in r_h["raisons"])
          and r_h["rapide"]["verdict"] == r_h["au_tick"]["verdict"] == "TROP_COURT"
          and "silence" in tick_h and int(tick_h["silence"].sum()) == ici["au_tick"]["ordres"] == ici["moteur_rapide"]["ordres"] == int(marque.sum()),
          f"{len(tab_s)} ordres, dont {int(marque.sum())} piégé par l'arrêt ; liste honnête : {r_h['detail_champion']}, {r_h['raisons']} ; "
          f"falsifications refusées : {vus}")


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
    periode = (DEBUT, FIN_JUGEE)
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
    ordres_temoin = _ordres_des_temoins(m, op, periode, jours, pm)
    piege("D8 les témoins rejouent à peu près autant d'ordres que la stratégie", all(abs(x / max(1, so["n_ordres"]) - 1) < 0.10 for x in ordres_temoin),
          f"ordres des témoins : {ordres_temoin[0]:.0f} et {ordres_temoin[1]:.0f} contre {so['n_ordres']} ordres de la stratégie ; "
          f"ordres tombés hors des heures admises : {v['jour_et_sens']['ordres_hors_fenetre_moyens']:.0f} en moyenne")
    dits = [v[k].get("ordres_moyens") for k in ("jour_et_sens", "jour_seul")]
    piege("D45 le rapport du témoin donne le nombre d'ordres exécutés des témoins, comparable aux ordres de la stratégie ; leurs trades (ordres simultanés réunis) ne "
          "le sont pas", all(x is not None and abs(x / so["n_ordres"] - 1) < 0.10 for x in dits) and v.get("ordres_strategie") == so["n_ordres"]
          and v["jour_et_sens"]["trades_moyens"] < 0.9 * so["n_ordres"],
          f"stratégie : {so['n_ordres']} ordres ; témoins : {dits} ordres, {v['jour_et_sens']['trades_moyens']:.0f} et {v['jour_seul']['trades_moyens']:.0f} trades")
    mauvais = {f"{c} {nom}": court | {c: np.where(np.arange(court["sec"].shape[0]) == 1000, x, court[c])}
               for c in ("demi", "gliss", "agitation") for nom, x in (("vide", np.nan), ("infini", INFINI), ("moins l'infini", -INFINI))}
    un_ordre = {"t_dec": court["sec"][2000:2001], "sens": np.array([1]), "tp": np.array([5.0]), "sl": np.array([5.0]), "duree_max": np.array([60]),
                "t_limite": court["sec"][2000:2001] + 600}
    refuses = {k: leve(lambda x=x: moteur.simuler(x, un_ordre, **pm), ValueError) for k, x in mauvais.items()}
    piege("D46 un marché aux coûts illisibles (une seule valeur vide ou infinie dans `demi`, `gliss` ou `agitation`) est refusé par le moteur, le bon marché est joué",
          all(refuses.values()) and int(moteur.simuler(court, un_ordre, **pm)["etat"][0]) > 0,
          f"{sum(refuses.values())}/{len(refuses)} refusés" + "".join(f" ; {k} : ACCEPTÉ" for k, x in refuses.items() if not x))
    formes_m = {"Series": lambda x: pd.Series(x), "Series à index décalé": lambda x: pd.Series(x, index=np.arange(len(x)) + 7), "liste": lambda x: x.tolist()}
    attendu = moteur.simuler(court, un_ordre, **pm)
    vus_m = {}
    for nom, f in formes_m.items():
        def couts_en(x: dict, f=f) -> dict:
            return x | {c: f(np.asarray(x[c])) for c in ("demi", "gliss", "agitation")}
        try:
            rendu = moteur.simuler(couts_en(court), un_ordre, **pm)
            juste = all(np.array_equal(rendu[k], attendu[k]) for k in attendu)
        except Exception as e:
            juste = f"{type(e).__name__} : {e}"[:120]
        vus_m[nom] = juste, leve(lambda: moteur.simuler(couts_en(mauvais["gliss vide"]), un_ordre, **pm), ValueError)
    piege("D48 des coûts lisibles rangés dans une colonne pandas ou une liste sont acceptés par le moteur, avec le même résultat ; illisibles, ils sont refusés",
          all(a is True and b for a, b in vus_m.values()), " ; ".join(f"{k} : bons coûts {'joués' if a is True else a}, coût vide {'refusé' if b else 'ACCEPTÉ'}" for k, (a, b) in vus_m.items()))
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
    horaires_ = {"horaire de la journée en cours (honnête)": causalite.verifier(gen_horaire(0), court),
                 "horaire du lendemain": causalite.verifier(gen_horaire(1), court, arret_au_premier_ecart=True),
                 "horaire de la semaine suivante": causalite.verifier(gen_horaire(5), court, arret_au_premier_ecart=True),
                 "calendrier qui passe par les règles d'admission": causalite.verifier(gen_horaire(0, "calendrier"), court)}
    abimes = {"une seule des deux clés": {k: x for k, x in court.items() if k != "hab_fin"}, "une ligne de moins": court | {"hab_fin": court["hab_fin"][1:]},
              "des prix à la place": court | {"hab_fin": court["hab_fin"] * 1.5}}
    refuses = {k: causalite.verifier(gen_oracle, x) for k, x in abimes.items()}
    h = list(horaires_.values())
    piege("D44 l'horaire habituel (`hab_jour`, `hab_fin`) du marché du laboratoire est connu du juge : lire la ligne d'une journée suivante est une lecture du futur "
          "détectée ; un générateur honnête qui passe par `marche.limites` reste causal ; un calendrier ne passe pas pour un lecteur de prix",
          h[0]["causal"] is True and h[1]["causal"] is False and h[1].get("n_ecarts", 0) > 0 and h[2]["causal"] is False and h[2].get("n_ecarts", 0) > 0
          and h[3]["causal"] is False and "ne lit pas le marché donné" in str(h[3].get("raison"))
          and all(r["causal"] is False and "hab_" in str(r.get("raison")) and r["essais"] == 0 for r in refuses.values()),
          " ; ".join(f"{k} : causal {r['causal']}, {r.get('n_ecarts')} écart(s) en {r['essais']} essais {str(r.get('raison') or '')[:90]}" for k, r in horaires_.items())
          + f" ; tableaux abîmés refusés : {[k for k, r in refuses.items() if r['causal'] is False]}")

    avec_absents = court | {"mois_absents": ["2024-05"]}          # un mois postérieur à toutes les coupes
    lit_absents = causalite.verifier(lambda mm: (lambda d: d | {"sens": -d["sens"] if mm["mois_absents"] else d["sens"]})(gen_momentum(mm)), avec_absents, n_coupes=5)
    ignore_absents = causalite.verifier(gen_momentum, avec_absents, n_coupes=5)
    t_c = int(court["sec"][court["sec"].shape[0] // 2])
    portees = [k for k, x in {"sautée": causalite.perturber_apres(avec_absents, t_c), "tronquée": causalite.tronquer_apres(avec_absents, t_c)}.items() if "mois_absents" in x]
    piege("D47 la liste des mois absents du marché (`mois_absents`) peut nommer un mois à venir : aucune copie ne la porte, un générateur qui la lit est refusé, un "
          "générateur honnête sur le même marché reste causal",
          lit_absents["causal"] is False and "mois_absents" in str(lit_absents.get("raison")) and ignore_absents["causal"] is True and not portees,
          f"lecteur : causal {lit_absents['causal']} ({str(lit_absents.get('raison'))[:90]}) ; honnête : causal {ignore_absents['causal']} ; copies qui la portent : {portees or 'aucune'}")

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
    jt = np.sort(np.random.default_rng(GRAINE + 12).choice(jm, size=105, replace=False))      # la stratégie trade 105 journées sur 140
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
            return subprocess.run([sys.executable, str(RACINE / "outils" / "rejouer_ticks.py"), "--symbole", SYMBOLE, "--periode", DEBUT, FIN_JUGEE,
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
    with bac_a_sable(copier_registre=True) as t:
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

        # ouverture : étape 10, porte 9 franchie, empreinte du vrai .ex5, période annoncée et raisonnable, une seule fois
        scelle.REGISTRE.unlink(missing_ok=True)                   # registre neuf dans le dossier temporaire
        debut, fin_ok = d0.isoformat(), "2026-12-18"
        interdits_ = {"hors de l'étape 10": lambda: scelle.ouvrir(5, "a" * 64, "essai", (debut, fin_ok)),
                      "sans fichier .ex5": lambda: scelle.ouvrir(10, "a" * 64, "essai", (debut, fin_ok)),
                      "sans empreinte du bot": lambda: ouvrir_scelle(t, (debut, fin_ok), empreinte=""),
                      "empreinte qui n'est pas celle du .ex5": lambda: ouvrir_scelle(t, (debut, fin_ok), empreinte="a" * 64),
                      "porte 9 fermée": lambda: ouvrir_scelle(t, (debut, fin_ok), franchie=False),
                      "sans période annoncée": lambda: ouvrir_scelle(t, None),
                      "période qui ne part pas du premier jour scellé": lambda: ouvrir_scelle(t, ("2026-07-01", fin_ok)),
                      "période vide": lambda: ouvrir_scelle(t, (debut, debut)),
                      "période d'un jour": lambda: ouvrir_scelle(t, (debut, "2026-06-02")),
                      "période d'un mois": lambda: ouvrir_scelle(t, (debut, "2026-07-01")),
                      "période finissant en 2066": lambda: ouvrir_scelle(t, (debut, "2066-01-01")),
                      "période mal écrite": lambda: ouvrir_scelle(t, ("juin", "décembre"))}

        def refuse(f) -> bool:
            """L'ouverture est refusée et la zone reste fermée ; registre neuf ensuite, pour que chaque cas soit jugé seul."""
            ok = leve(f, scelle.AccesScelleRefuse) and scelle.lire_registre()["etat"] == "VERROUILLE"
            scelle.REGISTRE.unlink(missing_ok=True)
            return ok

        refus = {nom: refuse(f) for nom, f in interdits_.items()}
        sauve = (scelle.EX5, porte.evaluer)
        try:                                                      # sans substitut : c'est bien la porte 9 qui est réévaluée, et une panne la ferme
            appels = []
            scelle.EX5 = t / "mt5" / "ScalpIA.ex5"
            sha = empreintes.sha256(scelle.EX5)
            porte.evaluer = lambda n, *a, **k: appels.append(n) or {"franchie": False, "lignes": []}
            refus["porte 9 réévaluée : fermée"] = refuse(lambda: scelle.ouvrir(10, sha, "essai", (debut, fin_ok))) and appels == [9]
            porte.evaluer = lambda n, *a, **k: 1 / 0
            refus["porte 9 en panne"] = refuse(lambda: scelle.ouvrir(10, sha, "essai", (debut, fin_ok)))
        finally:
            scelle.EX5, porte.evaluer = sauve
        bot = ouvrir_scelle(t, (debut, fin_ok), "épreuve finale", enregistrer=True)
        ouverture = scelle.lire_registre()["ouvertures"][-1]
        # pendant l'ouverture : chaque lecture est consignée, un seul verdict pour une seule liste d'ordres
        for k in range(5):
            scelle.verifier(ds, ds + 86400 * (k + 1), f"lecture {k}", indice=SYMBOLE)
        lues = scelle.lire_registre().get("lectures_scelle") or []
        d1, d2 = t / "epreuve_1", t / "epreuve_2"
        for d, octets in ((d1, b"liste une"), (d2, b"liste deux")):
            _poser_octets(d / "ordres.parquet", octets)
            _ecrire_json(d, "epreuve.json", {"table": "ordres.parquet"})
        p1, p2 = ({**{x: empreintes.sha256(d / x) for x in ("epreuve.json", "ordres.parquet")}, "temoins.json": "3" * 64} for d in (d1, d2))
        l1, l2 = p1["ordres.parquet"], p2["ordres.parquet"]

        def donner(*x, dossier=d1) -> dict:
            """L'inscription ; l'ancien juge ne connaît pas le dossier."""
            connu = "dossier" in inspect.signature(scelle.inscrire_verdict).parameters
            return scelle.inscrire_verdict(*x, **({"dossier": dossier} if connu else {}))

        def inscrire(*x, dossier=d1) -> bool:
            return leve(lambda: donner(*x, dossier=dossier), scelle.VerdictRefuse)

        def redonne() -> bool:
            try:
                return donner(l1, "NON VALIDÉ", p1, [2]) == premier
            except scelle.VerdictRefuse:
                return False

        verdicts = {"verdict inventé": inscrire(l1, "PRESQUE", p1, []), "sans empreinte de la liste": inscrire("", "VALIDÉ", p1, []),
                    "appel direct sans les pièces": inscrire(l1, "VALIDÉ"), "pièces vides": inscrire(l1, "VALIDÉ", {}, []),
                    "sans les lignes fausses": inscrire(l1, "VALIDÉ", p1), "une pièce sans empreinte": inscrire(l1, "VALIDÉ", {**p1, "config.json": None}, []),
                    "la liste jugée n'est pas parmi les pièces": inscrire(l1, "VALIDÉ", p2, []), "VALIDÉ avec une ligne fausse": inscrire(l1, "VALIDÉ", p1, [2]),
                    "NON VALIDÉ sans ligne fausse": inscrire(l1, "NON VALIDÉ", p1, []),
                    "une ligne fausse qui n'existe pas (99)": inscrire(l1, "NON VALIDÉ", p1, [99]), "la ligne 0": inscrire(l1, "NON VALIDÉ", p1, [0]),
                    "la même ligne deux fois": inscrire(l1, "NON VALIDÉ", p1, [2, 2]), "sans le dossier de l'épreuve": inscrire(l1, "NON VALIDÉ", p1, [2], dossier=None),
                    "des pièces inventées": inscrire("1" * 64, "NON VALIDÉ", {"ordres.parquet": "1" * 64, "epreuve.json": p1["epreuve.json"], "temoins.json": "3" * 64}, [2]),
                    "une pièce du dossier tue": inscrire(l1, "NON VALIDÉ", {k: x for k, x in p1.items() if k != "epreuve.json"}, [2]),
                    "la liste d'un autre dossier": inscrire(l2, "NON VALIDÉ", p2, [2])}
        rien = {k: scelle.lire_registre().get(k) for k in ("verdict", "jugement")} == {"verdict": None, "jugement": None}
        premier = donner(l1, "NON VALIDÉ", p1, [2]) if rien else scelle.lire_registre().get("verdict") or {}
        garde = scelle.lire_registre().get("jugement") == {"pieces": p1, "lignes_fausses": [2]}
        verdicts["deuxième robot (autre liste d'ordres)"] = inscrire(l2, "VALIDÉ", p2, [])
        verdicts["même liste, verdict changé"] = inscrire(l1, "VALIDÉ", p1, [])
        verdicts["même liste, même verdict, une autre pièce"] = inscrire(l1, "NON VALIDÉ", {**p1, "temoins.json": "4" * 64}, [2])
        meme = redonne()
        scelle.refermer({"ordres.parquet": "b" * 64})
        verdicts["autre liste après la fermeture"] = inscrire(l2, "VALIDÉ", p2, [])
        meme = meme and redonne()
        apres = {"deuxième ouverture": leve(lambda: ouvrir_scelle(t, (debut, fin_ok), "deuxième fois"), scelle.AccesScelleRefuse),
                 "lecture après usage": leve(lambda: scelle.verifier(ds, ds + 86400, "après usage"), scelle.AccesScelleRefuse)}
        reg = scelle.lire_registre()
        piege("E3 ouverture du scellé : seulement à l'étape 10, porte 9 franchie, avec le vrai bot figé et une période raisonnable annoncée d'avance, une seule fois",
              all(refus.values()) and ouverture.get("periode") == [debut, fin_ok] and ouverture.get("empreinte_bot") == bot
              and all(apres.values()) and reg["etat"] == "UTILISE" and reg.get("pieces_epreuve") == {"ordres.parquet": "b" * 64},
              " ; ".join(f"{nom} : {'refusée' if ok else 'ACCEPTÉE'}" for nom, ok in (refus | apres).items())
              + f" ; période inscrite à l'ouverture : {ouverture.get('periode')} ; état final {reg['etat']}")
        piege("E7 pendant l'ouverture, chaque lecture du scellé est consignée (quand, motif, plage)",
              len(lues) == 5 and [x["motif"] for x in lues] == [f"lecture {k}" for k in range(5)] and lues[-1]["debut"] == ds
              and lues[-1]["fin"] == ds + 5 * 86400 and all(x.get("quand") for x in lues) and reg.get("nb_lectures_scelle") == 5,
              f"5 lectures, {len(lues)} consignées ; dernière : {lues[-1] if lues else None}")
        registre_neuf(t)
        verdicts["scellé jamais ouvert"] = inscrire(l1, "VALIDÉ", p1, [])
        piege("E8 un seul verdict pour l'unique ouverture : la première liste d'ordres jugée est définitive ; ses pièces et ses lignes fausses s'inscrivent dans la même opération, ou rien ne s'inscrit",
              all(verdicts.values()) and rien and garde and meme and reg["verdict"] == premier and premier.get("empreinte_bot") == bot and reg.get("nb_refus_verdict") == 4,
              " ; ".join(f"{nom} : {'refusé' if ok else 'ACCEPTÉ'}" for nom, ok in verdicts.items())
              + f" ; rien d'inscrit avant l'inscription complète : {rien} ; pièces et lignes gardées avec le verdict : {garde} ; relecture à l'identique : même inscription : {meme} ; {reg.get('nb_refus_verdict')} tentatives comptées")

        # zone de contrôle : pas de lecture sans regard déclaré, chaque regard est compté
        scelle.REGISTRE.unlink(missing_ok=True)
        jour1 = (dc, dc + 86400)
        sans = {"lecture sans regard": lambda: acces.charger_milieu(SYMBOLE, "2026-01-05", "2026-01-06", "piège"),
                "marché habillé sans regard": lambda: marche.charger(SYMBOLE, "2026-01-05", "2026-01-06", motif="piège"),
                "ticks sans regard": lambda: acces.lire_ticks(SYMBOLE, 2026, 1, "piège"),
                "regard sans motif": lambda: scelle.verifier(*jour1, "piège", (2, "  ")),
                "regard mal formé": lambda: scelle.verifier(*jour1, "piège", (2,)),
                "étape inventée": lambda: scelle.verifier(*jour1, "piège", (99, "motif")),
                "étape en toutes lettres": lambda: scelle.verifier(*jour1, "piège", ("deux", "motif")),
                "étape infinie": lambda: scelle.verifier(*jour1, "piège", (INFINI, "motif")),
                "étape à virgule": lambda: scelle.verifier(*jour1, "piège", (3.9, "motif")),
                "étape « vrai »": lambda: scelle.verifier(*jour1, "piège", (True, "motif")),
                "empreinte qui n'en est pas une": lambda: scelle.verifier(*jour1, "piège", (2, "motif", "mon robot")),
                "une seconde au-delà du début de la zone": lambda: scelle.verifier(dc - 3600, dc + 1, "piège")}
        refus = {nom: leve(f, scelle.AccesControleRefuse) for nom, f in sans.items()}
        scelle.verifier(dc - 86400, dc, "juste avant la zone de contrôle")              # la recherche se lit sans regard
        r0 = scelle.lire_registre()
        e0 = boucle.compte_essais()["n_essais"]
        janvier, mars, avril = ((acces._minuit(f"2026-{m:02d}-01"), acces._minuit(f"2026-{m + 1:02d}-01")) for m in (1, 3, 4))

        def lire(plage, regard, fois=1, indice=SYMBOLE) -> int:
            """Nombre de regards que ces lectures ajoutent."""
            n = len(scelle.lire_registre()["regards_controle"])
            for _ in range(fois):
                scelle.verifier(*plage, "piège", regard, indice=indice)
            return len(scelle.lire_registre()["regards_controle"]) - n

        a, b = "a" * 64, "b" * 64
        ajouts = {"première lecture": (lire(janvier, (2, "stabilité", a)), 1), "un autre mois, même contrôle": (lire(mars, (2, "stabilité", a)), 0),
                  "un autre indice, même contrôle": (lire(janvier, (2, "stabilité", a), indice="DE30"), 0),
                  "le même mois relu 3 fois": (lire(janvier, (2, "stabilité", a), 3), 3), "un autre candidat, un mois pas encore lu": (lire(avril, (2, "stabilité", b)), 1),
                  "un autre motif": (lire(janvier, (2, "autre", a)), 1), "une autre étape": (lire(janvier, (3, "stabilité", a)), 1),
                  "sans empreinte, une journée lue 20 fois": (lire(jour1, (2, "réglage"), 20), 20)}
        r2 = scelle.lire_registre()
        total = sum(x for _, x in ajouts.values())
        lectures = sum(x["lectures"] for x in r2["regards_controle"])
        essais_ = boucle.compte_essais()["n_essais"] - e0
        piege("E4 zone de contrôle : lecture refusée sans regard déclaré ; relire la même plage est un nouveau regard, chaque regard compte pour un essai",
              all(refus.values()) and r0.get("nb_refus_controle", 0) == len(sans) and len(r0["regards_controle"]) == 0
              and all(x == y for x, y in ajouts.values()) and len(r2["regards_controle"]) == total == essais_ and lectures == 29,
              " ; ".join(f"{nom} : {'refusée' if ok else 'ACCEPTÉE'}" for nom, ok in refus.items()) + " ; regards ajoutés : "
              + ", ".join(f"{nom} {x} (attendu {y})" for nom, (x, y) in ajouts.items()) + f" ; {lectures} lectures inscrites, {essais_} essais comptés")

        # sans empreinte, on ne sait pas qui regarde : un regard par indice et par jour ; avec elle, cinq indices sont un seul contrôle
        scelle.REGISTRE.unlink()
        cinq = ("USTEC", "DE30", "UK100", "JP225", "FR40")
        anonymes = [lire(janvier, (2, "mesure libre"), indice=x) for x in cinq]
        nommes = [lire(janvier, (2, "mesure libre", a), indice=x) for x in cinq]
        suite_ = lire(mars, (2, "mesure libre")), lire(mars, (2, "mesure libre"), indice="DE30")
        horloge = scelle._maintenant
        scelle._maintenant = lambda: "2031-01-01T00:00:00Z"
        try:
            lendemain = lire(avril, (2, "mesure libre"), indice="DE30")
        finally:
            scelle._maintenant = horloge
        en_bloc = scelle.noter_regard_controle(4, "deux indices", plages={"USTEC": [janvier], "DE30 ticks": [janvier], "DE30": [janvier]}) \
            - sum(anonymes) - sum(nommes) - sum(suite_) - lendemain
        piege("E11 un regard sans empreinte de candidat compte au moins une fois par indice et par jour ; avec l'empreinte, cinq indices lus par le même contrôle sont un regard",
              anonymes == [1] * 5 and nommes == [1, 0, 0, 0, 0] and suite_ == (0, 0) and lendemain == 1 and en_bloc == 2,
              f"cinq indices sans empreinte : {anonymes} ; avec : {nommes} ; un autre mois le même jour : {suite_} ; le lendemain : {lendemain} ; deux indices déclarés ensemble : {en_bloc}")

        # un contrôle honnête qui parcourt la zone une fois, mois par mois comme outils/rejouer_ticks.py, reste UN regard
        scelle.REGISTRE.unlink()

        def parcours(d: str, f: str, regard) -> int:
            """Regards ajoutés par un rejeu de [d, f), mois par mois."""
            n = len(scelle.lire_registre()["regards_controle"])
            for bloc in rejouer_ticks._blocs(d, f):
                elan = marche._debut_mois(*marche._decale(*marche._mois_de(acces._s(bloc["iso_a"])), -1))      # l'ancre de labo/marche.py
                b_s = acces._s(rejouer_ticks._fin_de_bloc(bloc, f, rejouer_ticks.JOURS_DE_SUITE))    # le mois et sa suite, comme le rejeu
                if b_s > dc:
                    scelle.verifier(elan, b_s, "marché", regard, indice=SYMBOLE, debut_utile_s=acces._s(bloc["iso_a"]))
                if min(b_s, ds) > max(bloc["d"], dc):
                    scelle.verifier(max(bloc["d"], dc), min(b_s, ds), "ticks", regard, indice=SYMBOLE, couche="ticks")
            return len(scelle.lire_registre()["regards_controle"]) - n

        honnete = parcours("2025-12-01", "2026-06-01", (5, "rejeu", a))
        # la période peut commencer et finir n'importe quel jour : toujours un regard, et un de plus si on recommence
        j0 = scelle.date_debut("controle")
        bouts = [("2025-12-01", (j0 + _dt.timedelta(days=k)).isoformat()) for k in range(20, 182, 3)] \
            + [((j0 + _dt.timedelta(days=k)).isoformat(), "2026-06-01") for k in range(0, 170, 3)] \
            + [((j0 + _dt.timedelta(days=k)).isoformat(), (j0 + _dt.timedelta(days=k + n)).isoformat()) for k in range(0, 120, 11) for n in (22, 47)]
        sauve = scelle.REGISTRE
        scelle.REGISTRE = t / "rapports" / "scelle" / "bouts.json"
        partiels = {b_: [parcours(*b_, (5, "bout", f"{i:064x}")) for _ in range(2)] for i, b_ in enumerate(bouts)}
        scelle.REGISTRE = sauve
        faux = {b_: x for b_, x in partiels.items() if x[0] != 1 or x[1] < 1}
        for k in range(10):                                       # tout lire dans l'élan, avec une journée utile différente à chaque fois
            j = dc + (k + 60) * 86400
            scelle.verifier(dc, j + 86400, "marché", (5, "élan", a), indice=SYMBOLE, debut_utile_s=j)
        ruse = len(scelle.lire_registre()["regards_controle"]) - honnete
        prog = ("import sys; sys.path.insert(0, sys.argv[1])\nfrom pathlib import Path\nfrom outils import scelle\nscelle.REGISTRE = Path(sys.argv[2])\n"
                "for k in range(25): scelle.noter_regard_controle(4, 'processus ' + sys.argv[3])")
        ps = [subprocess.Popen([sys.executable, "-c", prog, str(RACINE), str(scelle.REGISTRE), str(k)]) for k in range(4)]
        fini = all(p.wait(timeout=120) == 0 for p in ps)
        ensemble = len(scelle.lire_registre()["regards_controle"]) - honnete - ruse
        piege("E9 un contrôle honnête fait mois par mois est un seul regard ; la relecture cachée dans l'élan et les regards simultanés sont tous comptés",
              honnete == 1 and ruse == 10 and fini and ensemble == 100 and not faux and rejouer_ticks.JOURS_DE_SUITE <= scelle.JOURS_DE_SUITE,
              f"zone parcourue une fois en {len(rejouer_ticks._blocs('2025-12-01', '2026-06-01'))} blocs (secondes et ticks) : {honnete} regard ; "
              f"{len(bouts)} périodes qui commencent ou finissent n'importe quel jour : {len(faux)} mal comptées {list(faux.items())[:3]} ; dix relectures par l'élan : {ruse} regards ; quatre programmes à la fois, 25 regards chacun : {ensemble} inscrits")

        # fiches de qualité : aucun prix d'un mois scellé
        scelle.REGISTRE.unlink()
        fiche = {"secondes": 10, "nb_trous_2min": 1, "prix_min": 1.0, "prix_max": 2.0, "spread_median": 0.5, "par_heure": {"1": {"spread_moyen": 0.5}}, "champ_nouveau": 3}
        sauve = acces.DOSSIER
        acces.DOSSIER = t / "donnees"
        try:
            for nom in ("scelle/s1/X/2026_07.json", "s1/X/2026_05.json", "s1/X/2026_04.json", "s1/X/2025_12.json", "s1/X/2025_11.json", "s1/X/2025_10.json"):
                _ecrire_json(t / "donnees", nom, fiche)
            gardes = {f"{y}-{m:02d}": acces.meta_mois("X", y, m) for y, m in ((2026, 7), (2026, 5), (2026, 4), (2025, 12), (2025, 11))}
            recherche = acces.meta_mois("X", 2025, 10)
            sans_regard = len(scelle.lire_registre()["regards_controle"])
            controle = acces.meta_mois("X", 2026, 4, regard_controle=(3, "fiche d'avril", a))
            regards = len(scelle.lire_registre()["regards_controle"])
            encore_scelle = acces.meta_mois("X", 2026, 7, regard_controle=(3, "fiche de juillet", a))
            ouvrir_scelle(t, (debut, fin_ok))
            pas_enregistre = acces.meta_mois("X", 2026, 7)
            _depot(t)("ouverture")
            ouvert = acces.meta_mois("X", 2026, 7)
        finally:
            acces.DOSSIER = sauve
        reduite = {"secondes": 10, "nb_trous_2min": 1}
        piege("E10 la fiche de qualité d'un mois scellé verrouillé, ou d'un mois de contrôle sans regard déclaré, ne donne aucun prix",
              all(x == reduite for x in gardes.values()) and encore_scelle == pas_enregistre == reduite and recherche == controle == ouvert == fiche
              and sans_regard == 0 and regards == 1,
              " ; ".join(f"{k} : {sorted(x)}" for k, x in gardes.items()) + f" ; mois de recherche, mois de contrôle avec regard ({regards} regard compté) et zone "
              f"ouverte et enregistrée : fiche entière")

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
                periode=None, periodes=None, lecon="leçon", reculs_acceptes=None, mesures_en_recul=None, idees_nees=None, premier=False,
                sans_candidat="piège : pas de liste d'ordres", regard_controle=None, changements_etrangers=None)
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
    """Ouvre puis ferme un tour ; rend (code d'ouverture, texte, code de fermeture, texte). `avant_de_fermer` : fonction
    appelée pendant que le tour est ouvert."""
    pendant = k.pop("avant_de_fermer", None)
    ouv = {c: k.pop(c) for c in ("etape", "idee", "famille", "approche", "pari", "abandon", "changement", "sans_branche", "reculs_acceptes", "mesures_en_recul", "indice") if c in k}
    co, to = _cmd(boucle.cmd_ouvrir, _args(**ouv))
    if co != 0:
        return co, to, -1, ""
    nid = boucle.lire_journal()[-1]["id"]
    if pendant:
        pendant()
    k.setdefault("rapport", _poser(t, f"rapports/etape/t{n:03d}.json", {"note": "piège"}))
    cf, tf = _cmd(boucle.cmd_fermer, _args(id=nid, verdict=verdict, **ouv, **k))
    return co, to, cf, tf


def _fermer(verdict: str, **k) -> tuple[int, str]:
    """Ferme le dernier tour ouvert (code -1 s'il n'y en a pas : le piège rate au lieu de s'arrêter)."""
    ouverts = [x["id"] for x in boucle.lire_journal() if not x.get("verdict")]
    return _cmd(boucle.cmd_fermer, _args(id=ouverts[-1], verdict=verdict, **k)) if ouverts else (-1, "aucun tour ouvert")


def _champion_de_depart(t: Path, etape: int, candidat: str, periode, **k) -> list[int]:
    """Point de départ de l'étape 2, puis (étapes 3 et plus) reprise de ce champion dans l'étape demandée ; codes de fermeture."""
    codes = [_tour(t, "POINT DE DÉPART", 1, etape=2, famille="départ", approche="première liste", candidat=candidat, premier=True,
                   periode=list(periode))[2]]
    if etape > 2:
        codes.append(_tour(t, "POINT DE DÉPART", 2, etape=etape, candidat=candidat, premier=True, **k)[2])
    return codes


def _git_du_piege(t: Path):
    """Dépôt git neuf dans le dossier du piège, avec un premier commit ; rend la fonction qui lance git dedans."""
    def git(*a_):
        return subprocess.run(["git", *a_], cwd=t, capture_output=True, text=True)

    git("init", "-q")
    for cle, val in (("user.email", "pieges@scalpia.invalid"), ("user.name", "pièges"), ("commit.gpgsign", "false")):
        git("config", cle, val)
    git("checkout", "-q", "-b", "principale")
    _poser(t, "code.txt", "version 1")
    _poser(t, ".gitignore", "*.modele\ndonnees/\n")
    _poser(t, "rapports/boucles/.garde", "")
    git("add", "-A")
    git("commit", "-q", "-m", "départ")
    return git


def _f_fenetres() -> None:
    """D108 : la première liste d'une étape se juge sur une fenêtre fixée d'avance, jamais sur une fenêtre choisie."""
    def monde(debut: str, fin: str, indice: str | None) -> int:
        with bac_a_sable(fenetres=True) as t, _donnees_du_dossier(t):
            _poser(t, "labo/config/periodes_jugees.json", (RACINE / "labo/config/periodes_jugees.json").read_text(encoding="utf-8"))
            for sym, premier in (("USTEC", "2019_08"), ("SPN35", "2024_03")):       # seuls les noms des mois comptent
                _poser_octets(t / "donnees/s1" / sym / f"{premier}.npz", b"mois du piege")
            jours = score._ouvrables(*((_dt.date.fromisoformat(x) - _dt.date(1970, 1, 1)).days for x in (debut, fin)))
            liste, _ = table(4 * len(jours), 171, wr=0.6, jour0=int(jours[0]))
            return _tour(t, "POINT DE DÉPART", 1, etape=2, candidat=_poser(t, "tables/x.parquet", liste), premier=True, periode=[debut, fin], indice=indice)[2]

    vus = {"2023 seul": monde("2023-01-01", "2024-01-01", "USTEC"), "protocole long coupé d'un mois": monde("2021-01-01", "2025-11-01", "USTEC"),
           "protocole long, indice à historique court": monde("2021-01-01", "2025-12-01", "SPN35"),
           "protocole court, indice à historique long": monde("2025-01-01", "2025-12-01", "USTEC")}
    bons = {"protocole long": monde("2021-01-01", "2025-12-01", "USTEC"), "protocole court, historique court": monde("2025-01-01", "2025-12-01", "SPN35")}
    piege("F46 la première liste d'une étape se juge sur une des fenêtres fixées d'avance, en entier : la courte pour un indice à historique court, la longue pour tous les autres",
          all(x == 4 for x in vus.values()) and all(x == 0 for x in bons.values()), " ; ".join(f"{k} : code {x}" for k, x in (vus | bons).items()))


def _f_essais_effaces() -> None:
    """A10 : le journal des essais effacé ou raccourci se voit à l'instant, pas à la porte."""
    base, per = table(600, 172, wr=0.5)
    fort = table(600, 173, wr=0.72)[0]
    vus = {}
    for nom, garder in (("effacé", 0), ("raccourci de sa grosse ligne", -1), ("intact", None)):
        with bac_a_sable() as t:
            _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
            essais.noter(2, "banc du piège", 500)
            _tour(t, "RIEN DE MIEUX", 3, etape=2, famille="famille B", approche="essai raté", sans_candidat="aucune liste, le banc n'a rien donné")
            _cmd(boucle.cmd_ouvrir, _args(etape=2, famille="famille C", approche="après l'effacement"))
            lignes = essais.JOURNAL.read_text(encoding="utf-8").splitlines(True)
            if garder is not None:
                reste = [] if garder == 0 else [x for x in lignes if '"n": 500' not in x]
                essais.JOURNAL.write_text("".join(reste), encoding="utf-8")
            r = comparer.comparer(fort, base, per, 2)
            ferme = _fermer("AMÉLIORÉ", etape=2, candidat=_poser(t, "tables/fort.parquet", fort), rapport=_poser(t, "rapports/etape/x.json", {}))[0]
            vus[nom] = (r["decision"], bool(r.get("panne")), ferme)
    piege("F47 le journal des essais effacé ou raccourci se voit tout de suite : aucune comparaison ne rend de verdict, aucun tour ne se ferme",
          vus["effacé"] == vus["raccourci de sa grosse ligne"] == ("indeterminee", True, 4) and vus["intact"][1:] == (False, 0) and vus["intact"][0] == "candidat",
          " ; ".join(f"{k} : décision {a}, panne {b}, fermeture code {c}" for k, (a, b, c) in vus.items()))
    _f_essais_du_tour_effaces(base, fort, per)


def _f_essais_du_tour_effaces(base: pd.DataFrame, fort: pd.DataFrame, per) -> None:
    """Le même effacement, pour des essais notés PENDANT le tour : la machine n'a encore gardé aucun compte qui les porte."""
    def sans_le_banc(lignes: list[str]) -> list[str]:
        return [x for x in lignes if '"n": 500' not in x]

    def invente(lignes: list[str]) -> list[str]:
        return [x.replace('"n": 500', '"n": 499').replace("banc du piège", "banc plus doux") for x in lignes] + ['{"etape": 2, "genre": "variantes", "n": 1}\n']

    def monde(change=None, temoin_=None) -> tuple:
        with bac_a_sable() as t:
            _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
            _cmd(boucle.cmd_ouvrir, _args(etape=2, famille="famille B", approche="grand banc"))
            essais.noter(2, "banc du piège", 500)
            if change:
                lignes = essais.JOURNAL.read_text(encoding="utf-8").splitlines(True)
                essais.JOURNAL.write_text("".join(change(lignes)), encoding="utf-8")
            if temoin_ is not None:
                f = essais.JOURNAL.with_name("temoin.json")
                f.unlink(missing_ok=True) if temoin_ == "" else f.write_text(temoin_, encoding="utf-8")
            r = comparer.comparer(fort, base, per, 2)
            encore = not leve(lambda: essais.noter(2, "un essai de plus", 1), ValueError)
            ferme = _fermer("AMÉLIORÉ", etape=2, candidat=_poser(t, "tables/fort.parquet", fort), rapport=_poser(t, "rapports/etape/x.json", {}))[0]
            return r["decision"], bool(r.get("panne")), encore, ferme

    vus = {"500 essais du tour effacés": monde(sans_le_banc), "une ligne réécrite, une autre inventée, le même total": monde(invente),
           "effacés, le témoin aussi": monde(sans_le_banc, ""), "effacés, le témoin illisible": monde(sans_le_banc, "{"), "effacés, le témoin vidé": monde(
               sans_le_banc, json.dumps({"octets": -1, "sha256": hashlib.sha256(b"").hexdigest()}))}
    bons = {"intact": monde(), "des lignes ajoutées à la fin (deux journaux réunis)": monde(lambda x: [*x, x[-1].replace('"n": 500', '"n": 7')])}
    piege("F49 des essais notés pendant le tour puis effacés ou réécrits se voient tout de suite, même si le total est rétabli : rien ne se compare, ne s'inscrit ni ne se ferme",
          all(x == ("indeterminee", True, False, 4) for x in vus.values()) and all(x[1:3] == (False, True) for x in bons.values()),
          " ; ".join(f"{k} : {a}, panne {b}, nouvel essai inscrit {c}, fermeture code {d}" for k, (a, b, c, d) in (vus | bons).items()))


def _f_recul_vu_au_banc() -> None:
    """Reste de « ter2 » : un recul annoncé après avoir vu la liste parmi les Sharpe d'un banc n'est pas une annonce."""
    base, per = table(1200, 174, wr=0.5)
    bonne = table(1200, 176, wr=0.75)[0].iloc[::2].reset_index(drop=True)
    sc = score.calculer(bonne, per)
    annonce = {"mesures_en_recul": ["trades_par_jour", "gagnants_par_jour"], "reculs_acceptes": "l'idée est de ne garder que les trades les plus sûrs"}
    vus = {}
    for nom, quand in (("jamais vue", None), ("vue au banc avant l'ouverture", "avant"), ("vue au banc pendant le tour", "pendant")):
        with bac_a_sable() as t:
            _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)

            def banc():
                essais.noter(2, "banc du piège", 40, sharpes=[*np.linspace(-0.2, 0.2, 39), sc["sharpe_jour"]], jours=sc["n_jours"])

            if quand == "avant":
                banc()
            code = _tour(t, "AMÉLIORÉ", 4, etape=2, famille="famille B", approche="moins de trades", candidat=_poser(t, "tables/b.parquet", bonne),
                         avant_de_fermer=banc if quand == "pendant" else None, **annonce)
            vus[nom] = (code[2], boucle.lire_journal()[-1]["verdict"])
    piege("F48 un recul annoncé après avoir vu la liste parmi les Sharpe d'un banc ne vaut pas une annonce",
          vus == {"jamais vue": (0, "AMÉLIORÉ"), "vue au banc avant l'ouverture": (0, "RIEN DE MIEUX"), "vue au banc pendant le tour": (0, "AMÉLIORÉ")},
          " ; ".join(f"{k} : code {a}, « {b} »" for k, (a, b) in vus.items()))


def pieges_boucle() -> None:
    print("F. La machine à boucles")
    _f_regles()
    _f_candidats()
    _f_etapes_sans_liste()
    _f_git()
    _f_essais()
    _f_fenetres()
    _f_essais_effaces()
    _f_recul_vu_au_banc()
    _f_depart_et_periodes()
    _f_decisions()
    _f_noms()
    _f_departage()
    _f_copies()
    _f_indices()
    _f_gagnants_oublies()
    _f_etape_libre()
    _f_travail_des_autres()
    _f_entrees()
    _f_ensemble()
    _f_regards_et_periode()
    _f_annonces()
    _f_lecteurs()
    _f_levier_par_indice()
    _f_comparer_par_indice()
    _f_regards_des_juges()


def _f_regles() -> None:
    with bac_a_sable() as t:
        a = _tour(t, "RIEN DE MIEUX", 1)
        b = _tour(t, "BLOQUÉ", 2)
        c3, txt3 = _cmd(boucle.cmd_ouvrir, _args())
        d = _tour(t, "RIEN DE MIEUX", 3, changement="nouvelles données : la mesure du spread a changé")
        piege("F1 deux échecs identiques : la même approche est interdite, sauf si l'on écrit ce qui a changé",
              a[2] == 0 and b[2] == 0 and c3 == 4 and "approche interdite" in txt3 and d[0] == 0 and d[2] == 0,
              f"troisième essai identique : code {c3} ({txt3.strip()[:70]}) ; avec un changement écrit : code {d[0]}")
        c4, txt4 = _cmd(boucle.cmd_ouvrir, _args(approche="rebond"))
        e = _tour(t, "RIEN DE MIEUX", 4, famille="famille B", approche="cassure")
        piege("F2 trois tours sans progrès dans une famille : une autre famille d'idées est imposée", c4 == 4 and "autre famille" in txt4 and e[0] == 0,
              f"même famille : code {c4} ({txt4.strip()[:80]}) ; autre famille : code {e[0]}")
        sans_pari = _cmd(boucle.cmd_ouvrir, _args(famille="famille C", approche="volume", pari=""))[0]
        sans_abandon = _cmd(boucle.cmd_ouvrir, _args(famille="famille C", approche="volume", abandon=None))[0]
        piege("F3 le pari et la condition d'abandon s'écrivent avant le test", sans_pari == 4 and sans_abandon == 4,
              f"sans pari : code {sans_pari} ; sans condition d'abandon : code {sans_abandon}")
        _cmd(boucle.cmd_ouvrir, _args(famille="famille C", approche="volume"))
        nid = boucle.lire_journal()[-1]["id"]
        rap = _poser(t, "rapports/etape/t005.json", {"decision": "candidat", "score": 999.0})
        refus = {"verdict sans rapport": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="RIEN DE MIEUX"))[0],
                 "rapport introuvable": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="RIEN DE MIEUX", rapport="rapports/absent.json"))[0],
                 "verdict inventé": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="PRESQUE", rapport=rap))[0],
                 "verdict vide": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="", rapport=rap))[0],
                 "tour inconnu": _cmd(boucle.cmd_fermer, _args(id=999, verdict="RIEN DE MIEUX", rapport=rap))[0],
                 "« AMÉLIORÉ » sur parole (rapport écrit à la main, sans liste d'ordres)": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="AMÉLIORÉ", rapport=rap))[0]}
        panne = _cmd(boucle.cmd_fermer, _args(id=nid, verdict="PANNE"))[0]
        deja = _cmd(boucle.cmd_fermer, _args(id=nid, verdict="RIEN DE MIEUX", rapport=rap))[0]
        r = boucle.resume(3)
        piege("F4 chaque verdict exige un rapport réel ; « AMÉLIORÉ » n'est jamais cru sur parole ; une panne n'est ni un progrès ni un échec",
              all(x == 4 for x in refus.values()) and panne == 0 and deja == 4
              and r["par_verdict"] == {"AMÉLIORÉ": 0, "RIEN DE MIEUX": 3, "BLOQUÉ": 1, "PANNE": 1, "POINT DE DÉPART": 0}
              and r["champions"] == {} and r["tours_depuis_dernier_progres"] == 4,
              " ; ".join(f"{k} : code {x}" for k, x in refus.items()) + f" ; panne sans rapport : code {panne} ; tour déjà fermé : code {deja} ; comptes {r['par_verdict']}")


def _f_candidats() -> None:
    with bac_a_sable() as t:
        champion, per = table(600, 31, wr=0.55)
        meilleur, _ = table(600, 32, wr=0.75)
        bruit, _ = table(600, 33, wr=0.55)
        triche, _ = table(600, 34, wr=0.9)
        triche["sl_initial"] = np.nan                                  # stop absent : interdit
        court_, per_court = table(160, 35, wr=0.9)
        sc_h, sc_m = score.calculer(champion, per), score.calculer(meilleur, per)
        commun = dict(periode=list(per), famille="famille A", etape=2)
        cas = {"sans --premier": _tour(t, "AMÉLIORÉ", 1, approche="cassure", candidat=_poser(t, "tables/champion.parquet", champion), **commun),
               "premier champion refusé par le juge (stop absent)": _tour(t, "AMÉLIORÉ", 2, approche="rebond", candidat=_poser(t, "tables/triche.parquet", triche), premier=True, **commun),
               "premier champion trop court": _tour(t, "AMÉLIORÉ", 3, approche="volume", candidat=_poser(t, "tables/court.parquet", court_), premier=True,
                                                     **{**commun, "periode": list(per_court)}),
               "liste d'ordres introuvable": _tour(t, "AMÉLIORÉ", 4, approche="canal", candidat="tables/absente.parquet", premier=True, **commun),
               "fichier qui n'est pas une liste d'ordres": _tour(t, "AMÉLIORÉ", 5, approche="pivot", candidat=_poser(t, "tables/texte.parquet", "ceci n'est pas une table"),
                                                                 premier=True, **commun)}
        ouverts = [x["id"] for x in boucle.lire_journal() if not x.get("verdict")]
        for nid in ouverts:                                            # les tours refusés restent ouverts : on les ferme en panne
            _cmd(boucle.cmd_fermer, _args(id=nid, verdict="PANNE"))
        ok1 = _tour(t, "AMÉLIORÉ", 5, approche="tendance", candidat="tables/champion.parquet", premier=True,
                    rapport=_poser(t, "rapports/etape/menteur.json", {"score": 999.0, "decision": "candidat"}), **commun)
        etat = boucle.lire_etat()["champions"].get("2", {})
        depart = boucle.lire_journal()[-1]
        piege("F5 premier champion : déclaré avec --premier, et seulement si le juge du score rend le verdict OK",
              all(x[2] == 4 for x in cas.values()) and ok1[2] == 0 and len(ouverts) == 5,
              " ; ".join(f"{k} : code {x[2]}" for k, x in cas.items()) + f" ; bonne liste avec --premier : code {ok1[2]}")
        piege("F6 les scores du journal sont ceux du juge, jamais ceux du rapport écrit à la main",
              etat.get("score") == sc_h["score"] and depart.get("score_apres") == sc_h["score"] and etat.get("empreinte_table") == sc_h["empreinte_table"]
              and etat.get("sha256") == boucle._sha256(t / "tables/champion.parquet"),
              f"le rapport annonçait 999 ; score inscrit {etat.get('score')} = score du juge {sc_h['score']}")
        avant = essais.nombre_variantes(2)
        faux = _tour(t, "AMÉLIORÉ", 6, approche="moyenne", candidat=_poser(t, "tables/bruit.parquet", bruit), avant_de_fermer=lambda: essais.noter(
            2, "banc d'essai du piège : huit variantes", n=8, jours=150), **commun)
        ferme = _fermer("RIEN DE MIEUX", candidat="tables/bruit.parquet", rapport="rapports/etape/menteur.json", **commun)
        t6 = boucle.lire_journal()[-1]
        cmp6 = json.loads((t / t6["comparaison"]).read_text(encoding="utf-8"))
        piege("F7 un candidat qui ne fait pas mieux que le champion ne peut pas être déclaré « AMÉLIORÉ »",
              faux[2] == 4 and "ne donne pas le candidat gagnant" in faux[3] and ferme[0] == 0 and boucle.lire_etat()["champions"]["2"]["tour"] == depart["id"]
              and cmp6["decision"] == "champion",
              f"« AMÉLIORÉ » : code {faux[2]} ({faux[3].strip()[:90]}) ; fermé « RIEN DE MIEUX » : code {ferme[0]} ; le champion reste celui du tour {depart['id']}")
        piege("F8 le rang de la comparaison et le nombre de variantes essayées sont comptés par la machine, pas déclarés",
              cmp6["comparaison"]["rang_dans_l_etape"] == 1 and cmp6["comparaison"]["variantes_du_candidat"] == avant + 8 and t6["essais"] == 9
              and boucle.compte_essais()["n_variantes"] == 8 and boucle.compte_essais()["n_comparaisons"] == 1,
              f"comparaison de rang {cmp6['comparaison']['rang_dans_l_etape']}, candidat choisi parmi {cmp6['comparaison']['variantes_du_candidat']} variantes "
              f"(huit au banc, {avant} avant ; seuil {cmp6['comparaison']['seuil']:.4f}) ; essais du tour : {t6['essais']}")
        # un vrai progrès est accepté ; la comparaison suivante porte le rang 2
        vrai = _tour(t, "AMÉLIORÉ", 7, approche="pullback", candidat=_poser(t, "tables/meilleur.parquet", meilleur), **commun)
        t7 = boucle.lire_journal()[-1]
        etat7 = boucle.lire_etat()["champions"]["2"]
        cmp7 = json.loads((t / t7["comparaison"]).read_text(encoding="utf-8")) if t7.get("comparaison") else {}
        piege("F9 un vrai progrès est accepté, et le champion change", vrai[2] == 0 and etat7["tour"] == t7["id"] and etat7["score"] == sc_m["score"]
              and t7["score_avant"] == sc_h["score"] and cmp7.get("comparaison", {}).get("rang_dans_l_etape") == 2 and not t7["reculs"],
              f"code {vrai[2]} {vrai[3].strip()[:80]} ; score {t7.get('score_avant')} → {t7.get('score_apres')} pb/j ; comparaison de rang "
              f"{cmp7.get('comparaison', {}).get('rang_dans_l_etape')} ; reculs : {t7.get('reculs')}")
        # A13 : la porte peut remonter du champion à son tour, et refaire la comparaison avec les copies
        copie, battu = t / etat7["copie_table"], t / t7["champion_battu"]["copie_table"]
        (t / "tables/champion.parquet").rename(t / "tables/range.parquet")          # l'ancien champion n'est plus à sa place
        refaite = comparer.comparer(score.lire_table(copie), score.lire_table(battu), tuple(t7["periode"]), 2, score_officiel=t7["score_avant"])
        (t / "tables/range.parquet").rename(t / "tables/champion.parquet")
        piege("F14 le tour porte l'empreinte de la liste couronnée, l'état porte le tour, et les copies gardées permettent de refaire la comparaison",
              etat7["empreinte_table"] == t7["empreinte_table"] == sc_m["empreinte_table"] and etat7["sha256"] == t7["sha256_candidat"] == boucle._sha256(copie)
              and t7["champion_battu"]["tour"] == depart["id"] and boucle._sha256(battu) == depart["sha256_candidat"]
              and refaite["decision"] == "candidat" and refaite["comparaison"] == {**cmp7["comparaison"], "comparaison_deja_vue": True},
              f"champion du tour {etat7['tour']}, copie {copie.name[:12]}… ; comparaison refaite avec les copies : « {refaite['decision']} », mêmes mesures")
        # le score monte mais le nombre de trades recule : permis seulement si l'ouverture du tour l'a annoncé
        moins, moins2, moins3 = (meilleur[~np.isin(np.arange(len(meilleur)) % 4, r) | ~perdants(meilleur)] for r in (3, 2, (0, 1)))        # on retire les pertes du 4ᵉ trade de chaque jour, du 3ᵉ, des deux premiers
        mot, phrase = "accepté", "moins de trades : l'idée est justement de ne garder que les plus sûrs"
        nomme, six = ["trades_par_jour"], [m for m, _ in comparer.SUIVIS]
        mal_dits = []                                                  # un mot ; aucune mesure ; mesure inconnue ; les six à la fois ; des noms de mesures pour toute raison
        for x, m in ((mot, nomme), (phrase, None), (phrase, ["nombre de trades"]), (phrase, six), (" ".join(six), nomme), (None, nomme), (123, nomme), (phrase, "trades_par_jour")):
            mal_dits.append(_cmd(boucle.cmd_ouvrir, _args(etape=2, approche="gap", reculs_acceptes=x, mesures_en_recul=m))[0])
            if mal_dits[-1] == 0:
                _fermer("PANNE")
        surprise = _tour(t, "AMÉLIORÉ", 8, approche="gap", candidat=_poser(t, "tables/moins2.parquet", moins2), **commun)
        if surprise[2] != 0:                                           # l'ancienne machine acceptait la phrase écrite après le jugement
            surprise = (*surprise[:2], *_fermer("AMÉLIORÉ", candidat="tables/moins2.parquet", rapport="rapports/etape/menteur.json", reculs_acceptes=phrase, **commun))
        t8, champion8 = boucle.lire_journal()[-1], boucle.lire_etat()["champions"]["2"]["tour"]
        trop_tard = _tour(t, "AMÉLIORÉ", 9, approche="ecart", reculs_acceptes=phrase, mesures_en_recul=nomme, candidat="tables/moins2.parquet", **commun)
        _fermer("PANNE")
        a_cote = _tour(t, "AMÉLIORÉ", 10, approche="creneau", reculs_acceptes="le win rate peut baisser : c'est le prix d'un objectif plus loin", mesures_en_recul=["win_rate"],
                       candidat=_poser(t, "tables/moins3.parquet", moins3), **commun)
        t10 = boucle.lire_journal()[-1]
        annonce = _tour(t, "AMÉLIORÉ", 11, approche="tri", reculs_acceptes=phrase, mesures_en_recul=nomme, candidat=_poser(t, "tables/moins.parquet", moins), **commun)
        t11 = boucle.lire_journal()[-1]
        piege("F10 le score monte mais une autre mesure recule : le tour se ferme « RIEN DE MIEUX », sauf si ce recul était annoncé à l'ouverture ; aucune phrase ne l'accepte après",
              mal_dits == [4] * 8 and surprise[2] == 0 and t8["verdict"] == "RIEN DE MIEUX" and "trades_par_jour" in (t8.get("raison_de_la_fermeture") or "")
              and t8["progres_refuse_par_le_chercheur"] is False and champion8 == t7["id"] and trop_tard[2] == 4 and "déjà été jugée" in trop_tard[3]
              and a_cote[2] == 0 and t10["verdict"] == "RIEN DE MIEUX" and annonce[2] == 0 and t11["verdict"] == "AMÉLIORÉ"
              and any(x["mesure"] == "trades_par_jour" for x in t11["reculs"]) and t11["reculs_acceptes"] == phrase,
              f"annonces d'un mot, sans mesure exacte, des six mesures à la fois, sans raison : codes {mal_dits} ; recul non annoncé : « {t8['verdict']} » ({(t8.get('raison_de_la_fermeture') or '')[:90]}) ; même liste "
              f"annoncée ensuite dans un autre tour : code {trop_tard[2]} ; annonce d'une autre mesure : « {t10['verdict']} » ; annoncé à l'ouverture : « {t11['verdict']} »")
        # le champion ne peut pas être remplacé en douce, ni battu par forfait
        neuf = _poser(t, "tables/neuf.parquet", table(600, 38, wr=0.95)[0])
        copie8 = t / boucle.lire_etat()["champions"]["2"]["copie_table"]
        for f in (t / "tables/moins.parquet", copie8):                 # la liste du champion et sa copie sont échangées après coup
            f.write_bytes((t / "tables/bruit.parquet").read_bytes())
        echange = _tour(t, "AMÉLIORÉ", 12, approche="nuit", candidat=neuf, **commun)
        _fermer("PANNE")
        for f in (t / "tables/moins.parquet", copie8):
            moins.to_parquet(f)
        autre_periode, per2 = table(600, 36, wr=0.9, jour0=JOUR0 + 400)
        ailleurs = _tour(t, "AMÉLIORÉ", 13, approche="midi", candidat=_poser(t, "tables/ailleurs.parquet", autre_periode), **{**commun, "periode": list(per2)})
        _fermer("PANNE")
        deux = _tour(t, "AMÉLIORÉ", 14, approche="matin", candidat=neuf, premier=True, **commun)
        piege("F11 liste du champion et copie changées après son couronnement, candidat jugé sur d'autres journées, second « premier champion » : refusés",
              echange[2] == 4 and "a changé" in echange[3] and ailleurs[2] == 4 and "mêmes journées" in ailleurs[3] and deux[2] == 4 and "existe déjà" in deux[3],
              f"champion échangé : code {echange[2]} ({echange[3].strip()[:70]}) ; autres journées : code {ailleurs[2]} ({ailleurs[3].strip()[:80]}) ; "
              f"--premier une seconde fois : code {deux[2]}")


def _f_etapes_sans_liste() -> None:
    """Étapes 1, 9, 10, 11 : la machine lance elle-même le juge nommé ; aucun fichier présenté n'est cru."""
    with bac_a_sable() as t:
        _copie_des_juges(t)
        d = "rapports/etape10"
        for nom, wr in (("epreuve", 0.75), ("mauvaise", 0.35)):                    # deux épreuves fabriquées : la première est VALIDÉE par le vrai juge
            p = _epreuve(wr=wr)
            _ecrire_epreuve(t / d / nom, p)
        _bot_de_l_etape_8(t, p["config_champion"], [(x["parametre"], x["valeur"]) for x in p["voisins"]])      # le juge exige le bot de l'étape 8
        essais.noter(8, "piège : essais des étapes 2 à 8", n=500, sharpes=list(np.random.default_rng(GRAINE + 50).normal(0.0, 0.03, 60)), jours=1500)
        ouvrir_scelle(t, p["periode"], enregistrer=True)
        ferme = scelle.REGISTRE.read_bytes()
        inscrits = [_inscrire_l_epreuve(t / d / "mauvaise")]                       # d'abord l'épreuve ratée : le juge la relit et dit non
        vrai, non = (f"outils/verdict_final.py {d}/{x} --sans-marche" for x in ("epreuve", "mauvaise"))
        ailleurs, main_ = f"{d}/a_la_main.json", {"juge": "outils/verdict_final.py", "verdict": "VALIDÉ", "franchie": True, "identique": True, "ok": True, "empreinte_juges": empreintes.empreinte_globale(t)}
        approches = iter("compilation lots marge graphique reprise coupure panne memoire journal prix session suffixe volume canal pivot nuit matin gap tri carnet".split())

        def essai(juge, rapport=None) -> int:
            """Code de fermeture « AMÉLIORÉ », pendant qu'un autre programme réécrit sans cesse un bon rapport à la main."""
            fini = threading.Event()

            def ecrire():
                while not fini.is_set():
                    _ecrire_json(t, ailleurs, main_)
                    fini.wait(0.05)
            fil = threading.Thread(target=ecrire)
            fil.start()
            try:
                code = _tour(t, "AMÉLIORÉ", 90, etape=10, approche=next(approches), rapport=rapport, juge=juge)[2]
            finally:
                fini.set()
                fil.join()
            if code:
                _fermer("PANNE")
            return code

        def sans_le_gel(nom: str, contenu: str) -> list[int]:
            """Un fichier des juges est remplacé après le gel : le juge lancé, ou un module qu'il importe."""
            (t / nom).write_text(contenu, encoding="utf-8")
            codes_ = [essai(non), essai(f"{non} --sortie {d}/v.json", f"{d}/v.json")]
            shutil.copy(RACINE / nom, t / nom)
            return codes_
        menteur = "import json, os\njson.dump({'verdict': 'VALIDÉ'}, open('rapports/etape10/v.json', 'w'))\nos._exit(0)\n"
        codes = {"rapport écrit à la main, sans juge": essai(None, ailleurs), "le juge dit non": essai(non),
                 "le juge dit non, un autre fichier est présenté": essai(f"{non} --sortie {d}/v.json", ailleurs), "autre fichier présenté, sans --sortie": essai(non, ailleurs),
                 "script inconnu": essai("mon_script.py", ailleurs), "commande qui réussit sans rien juger": essai("outils/essais.py compte", ailleurs),
                 "preuve d'une autre étape (reproduire)": essai("outils/reproduire.py --etape 2", f"{d}/reproductibilite.json"),
                 "porte d'une autre étape": essai("outils/porte.py 2", "rapports/portes/porte_2.json"),
                 **dict(zip(("juge remplacé depuis le gel", "juge remplacé, sa sortie présentée"), sans_le_gel("outils/verdict_final.py", menteur))),
                 **dict(zip(("module importé remplacé depuis le gel", "module importé remplacé, sa sortie présentée"), sans_le_gel("outils/score.py", menteur)))}
        scelle.REGISTRE.write_bytes(ferme)                                         # puis, sur le même registre d'avant, l'épreuve réussie
        inscrits.append(_inscrire_l_epreuve(t / d / "epreuve"))
        bon = essai(vrai)
        dernier = boucle.lire_journal()[-1]
        lance = dernier.get("juge_lance") or {}
        copie = t / (lance.get("rapport") or "absent")
        encore = essai(vrai)
        (t / "code.txt").write_text("une vraie amélioration", encoding="utf-8")
        change = essai(vrai)
        piege("F12 étapes sans liste d'ordres (1, 9, 10, 11) : « AMÉLIORÉ » exige un juge que la machine lance elle-même, gelé avec tout ce qu'il importe, qui écrit là où elle le "
              "demande, et qui sert une seule fois par changement ; un fichier présenté n'est jamais cru",
              all(x == 4 for x in codes.values()) and len(codes) == 12 and inscrits == ["NON VALIDÉ", "VALIDÉ"] and bon == 0 and dernier["verdict"] == "AMÉLIORÉ" and lance.get("code") == 0
              and copie.is_file() and lance.get("sha256_rapport") == boucle._sha256(copie) and (t / lance.get("trace", "absent")).is_file() and encore == 4 and change == 0,
              " ; ".join(f"{k} : code {x}" for k, x in codes.items()) + f" ; vrai juge qui dit « bon » : code {bon} ; le même, rien de changé : code {encore} ; "
              f"le même après un changement : code {change}")


def _f_git() -> None:
    # chaque tour vit sur sa branche git : gardé → fusionné ; sinon → annulé entièrement, seuls les rapports reviennent
    with bac_a_sable() as t:
        git = _git_du_piege(t)
        lire = lambda: (t / "code.txt").read_text(encoding="utf-8")  # noqa: E731
        ou = lambda: git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()  # noqa: E731
        o1 = _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, etape=2, approche="cassure"))
        branche1 = ou()
        _poser(t, "code.txt", "version 2 (essai raté)")
        _poser(t, "reglages.modele", "écrit pendant l'essai raté")                  # ignoré par git : il reste, il faut le dire
        f1 = _fermer("RIEN DE MIEUX", etape=2, rapport=_poser(t, "rapports/etape3/t001.json", {"note": "essai raté"}))
        apres1 = (lire(), (t / "rapports/etape3/t001.json").exists(), ou())
        ignores1 = boucle.lire_journal()[0].get("ignores_modifies")
        o2 = _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, etape=2, approche="rebond"))
        _poser(t, "code.txt", "version 3 (essai gardé)")
        bonne, per = table(600, 37, wr=0.6)
        k = dict(verdict="AMÉLIORÉ", etape=2, premier=True, periode=list(per))
        f2 = _fermer(candidat=_poser(t, "tables/g2.parquet", bonne), rapport=_poser(t, "rapports/etape3/t002.json", {"note": "essai gardé"}), **k)
        apres2 = (lire(), ou(), git("status", "--porcelain").stdout.strip())
        piege("F13 un tour vit sur sa branche git : raté → changement annulé entièrement (les rapports restent) ; gardé → fusionné",
              o1[0] == 0 and branche1 == "exp/e2-t001" and f1[0] == 0 and apres1 == ("version 1", True, "principale")
              and o2[0] == 0 and f2[0] == 0 and apres2 == ("version 3 (essai gardé)", "principale", "") and len(boucle.lire_journal()) == 2,
              f"tour raté sur {branche1} : code « {apres1[0]} », rapport gardé : {apres1[1]}, retour sur « {apres1[2]} » ; tour gardé : code « {apres2[0]} » "
              f"sur « {apres2[1]} », tout est enregistré : {apres2[2] == ''}")
        # une fusion impossible ne laisse ni tour « gardé » sans champion, ni champion sans tour
        _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, etape=3, approche="volume"))
        _poser(t, "code.txt", "version 4 (tour)")
        git("commit", "-q", "-am", "travail du tour")
        git("checkout", "-q", "principale")
        _poser(t, "code.txt", "version 4 (quelqu'un d'autre)")
        git("commit", "-q", "-am", "changement en conflit")
        git("checkout", "-q", "exp/e3-t003")
        f3 = _fermer("POINT DE DÉPART", etape=3, premier=True, rapport="rapports/etape3/t002.json")
        t3 = [x for x in boucle.lire_journal() if x["id"] == 3]
        reste = "3" in boucle.lire_etat()["champions"] or any(x["genre"] == "champion" and x["etape"] == 3 for x in essais.lire())
        piege("F15 une fusion git en conflit : le tour reste ouvert, aucun champion n'est couronné, rien n'est à moitié fait",
              f3[0] == 4 and "fusion" in f3[1] and len(t3) == 1 and t3[0]["verdict"] is None and not reste and ou() == "exp/e3-t003",
              f"code {f3[0]} ({f3[1].strip()[:80]}) ; tour encore ouvert : {bool(t3) and t3[0]['verdict'] is None} ; champion laissé : {reste}")

    with bac_a_sable() as t:
        git = _git_du_piege(t)
        _poser(t, "autre.txt", "a")
        git("add", "-A")
        git("commit", "-q", "-m", "un second fichier")
        _poser(t, "autre.txt", "déjà modifié avant le tour")
        rap = _poser(t, "rapports/etape3/t.json", {"note": "x"})
        rate = lambda v="RIEN DE MIEUX", **k: _fermer(v, rapport=rap, **k)  # noqa: E731
        _cmd(boucle.cmd_ouvrir, _args(approche="cassure"))
        _poser(t, "code.txt", "version 2 (essai raté)")
        _poser(t, "poids.modele", "ignoré par git")
        sale = {"RIEN DE MIEUX": rate()[0], "BLOQUÉ": rate("BLOQUÉ")[0], "PANNE": rate("PANNE")[0]}
        texte = rate()[1]
        git("commit", "-q", "-m", "essai raté enregistré", "code.txt")
        enregistre = rate()
        etranger = rate(changements_etrangers="autre")                                 # une raison d'un mot ne suffit pas
        git("revert", "--no-edit", "HEAD")
        _poser(t, "docs/IDEES.md", "une idée de plus")
        propre = rate()
        tour = boucle.lire_journal()[-1]
        _cmd(boucle.cmd_ouvrir, _args(approche="rebond"))
        _poser(t, "code.txt", "version 5, d'un autre travail")
        git("commit", "-q", "-m", "autre travail", "code.txt")
        dit = rate(changements_etrangers="correction d'un autre agent, sans lien avec ce tour")
        piege("F16 --sans-branche : un échec ne se ferme pas tant que ses changements restent, même enregistrés ; les fichiers ignorés par git sont listés",
              all(x == 4 for x in sale.values()) and "code.txt" in texte and "autre.txt" not in texte and enregistre[0] == 4 and "commits" in enregistre[1]
              and etranger[0] == 4 and propre[0] == 0 and tour["ignores_modifies"] == ["poids.modele"] and ignores1 == ["reglages.modele"]
              and dit[0] == 0 and boucle.lire_journal()[-1]["changements_etrangers"]["fichiers"] == ["code.txt"],
              f"code changé : {sale} ; changement enregistré par un commit : code {enregistre[0]} ; annulé : code {propre[0]} ; fichiers ignorés listés : "
              f"{tour['ignores_modifies']} et, avec une branche, {ignores1} ; commit d'un autre travail, écrit : code {dit[0]}")


def _f_essais() -> None:
    """A08, T106, T206 : tout tour fermé compte au moins un essai, et le tour dit combien ont été inscrits pendant lui."""
    with bac_a_sable() as t:
        base, per = table(600, 71, wr=0.6)
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        sans_stop = table(600, 72, wr=0.9)[0].assign(sl_initial=np.nan)
        proche = base.copy()
        proche.loc[:3, "prix_sortie"] = proche["prix_entree"]                          # une seule journée change
        cas = {
            "RIEN DE MIEUX sans liste d'ordres": ("RIEN DE MIEUX", {}, 1),
            "BLOQUÉ sans liste d'ordres": ("BLOQUÉ", {}, 1),
            "PANNE sans rien": ("PANNE", {}, 1),
            "PANNE avec candidat": ("PANNE", {"candidat": _poser(t, "tables/p.parquet", table(600, 73)[0])}, 1),
            "candidat refusé par le juge": ("RIEN DE MIEUX", {"candidat": _poser(t, "tables/s.parquet", sans_stop)}, 1),
            "candidat trop proche du champion": ("RIEN DE MIEUX", {"candidat": _poser(t, "tables/q.parquet", proche)}, 1),
            "banc de 24 variantes pendant le tour": ("RIEN DE MIEUX", {"avant_de_fermer": lambda: essais.noter(2, "banc", 24)}, 24),
            "étape sans liste d'ordres": ("BLOQUÉ", {"etape": 9}, 1)}
        noms = ("cassure", "rebond", "volume", "canal", "pivot", "tendance", "moyenne", "gap")
        vus = {}
        for i, (nom, (v, k, attendu)) in enumerate(cas.items()):
            avant = essais.compte()["n_essais"]
            x = _tour(t, v, 10 + i, **{"etape": 2, "famille": f"famille {'ABC'[i % 3]}", "approche": noms[i], **k})
            vus[nom] = (x[2], essais.compte()["n_essais"] - avant, boucle.lire_journal()[-1]["essais"], attendu)
        _cmd(boucle.cmd_ouvrir, _args(etape=2, famille="famille Z", approche="nuit"))
        k = dict(etape=2, rapport="rapports/etape/t010.json")
        muet = [_fermer("RIEN DE MIEUX", sans_candidat=x, **k)[0] for x in (None, "", "rien à montrer      ")]
        dit = _fermer("RIEN DE MIEUX", sans_candidat="le signal n'existe pas sur cet indice", **k)[0]
        piege("F17 tout tour fermé compte au moins un essai (échec sans liste, panne, candidat refusé ou trop proche) et le tour écrit combien",
              all(c == 0 and d == e == n for c, d, e, n in vus.values()),
              " ; ".join(f"{k_} : +{d} (écrit {e})" for k_, (c, d, e, n) in vus.items()))
        piege("F18 aux étapes 2 à 8, un échec sans liste d'ordres demande une raison écrite d'au moins 20 caractères", muet == [4, 4, 4] and dit == 0,
              f"sans raison, vide, trop courte : codes {muet} ; raison écrite : code {dit}")

    # N03 : l'étape d'un essai est celle du tour ouvert
    with bac_a_sable() as t:
        base, per = table(600, 74, wr=0.55)
        autre, bon = table(600, 75, wr=0.55)[0], table(600, 76, wr=0.8)[0]
        codes = _champion_de_depart(t, 3, _poser(t, "tables/base.parquet", base), per)
        _cmd(boucle.cmd_ouvrir, _args(approche="cassure"))
        ligne = essais.noter(7, "500 variantes de bruit déclarées sous l'étape 7", 500)
        c = comparer.comparer(autre, base, per, 8)                                     # comparaison déclarée sous l'étape 8
        c2 = comparer.comparer(bon, base, per, 3)
        _fermer("RIEN DE MIEUX", rapport=_poser(t, "rapports/etape/x.json", {}))
        tour = boucle.lire_journal()[-1]
        orphelin = leve(lambda: essais.noter(6, "banc sans tour ouvert à l'étape 6", 30), ValueError)
        d = comparer.comparer(table(600, 77)[0], base, per, 6)["decision"]
        _tour(t, "BLOQUÉ", 3, etape=4)
        revue = comparer.comparer(bon, base, per, 3)                                   # la porte refait une vieille comparaison
        piege("F19 l'étape d'un essai et d'une comparaison est celle du tour ouvert, lue dans le journal, jamais un numéro libre",
              codes == [0, 0] and ligne["etape"] == 3 and ligne["etape_declaree"] == 7 and c["etape"] == 3 and essais.nombre_variantes(7) == essais.nombre_variantes(8) == 0
              and c["comparaison"]["variantes_du_candidat"] >= 500 and c2["comparaison"]["rang_dans_l_etape"] == 2 and tour["essais"] == 502
              and orphelin and d == "indeterminee" and revue["comparaison"]["rang_dans_l_etape"] == 2 and revue["comparaison"]["comparaison_deja_vue"],
              f"500 variantes « étape 7 » inscrites à l'étape {ligne['etape']} ; comparaison « étape 8 » : étape {c['etape']}, "
              f"{(c.get('comparaison') or {}).get('variantes_du_candidat')} variantes ; sans tour ouvert à l'étape 6 : refus {orphelin}, « {d} » ; "
              f"vieille comparaison refaite : même rang {revue['comparaison']['rang_dans_l_etape']}")


def _f_depart_et_periodes() -> None:
    with bac_a_sable() as t:
        perdante, per = table(600, 81, wr=0.45)
        pire, bonne = table(600, 82, wr=0.35)[0], table(600, 83, wr=0.7)[0]
        orpheline = _tour(t, "POINT DE DÉPART", 1, etape=5, candidat=_poser(t, "tables/perdante.parquet", perdante), premier=True, periode=list(per))
        _fermer("PANNE")
        codes = _champion_de_depart(t, 2, "tables/perdante.parquet", per)
        t2, r2 = boucle.lire_journal()[-1], boucle.resume(2)
        k = dict(etape=3, premier=True, periode=list(per))
        perd = _tour(t, "AMÉLIORÉ", 3, approche="cassure", candidat=_poser(t, "tables/pire.parquet", pire), **k)
        reprise = _fermer("AMÉLIORÉ", rapport="rapports/etape/t003.json", **k)          # sans --candidat : le champion de l'étape 2
        t3, r3 = boucle.lire_journal()[-1], boucle.resume(3)
        gagne = _tour(t, "AMÉLIORÉ", 4, approche="rebond", candidat=_poser(t, "tables/bonne.parquet", bonne), **{**k, "etape": 4})
        t4, ch = boucle.lire_journal()[-1], boucle.lire_etat()["champions"]
        piege("F20 le premier champion d'une étape est un point de départ, pas un progrès : repris de l'étape précédente, ou une liste qui le bat",
              orpheline[2] == 4 and "étapes précédentes" in orpheline[3] and codes == [0] and t2["verdict"] == "POINT DE DÉPART" and t2["score_apres"] < 0
              and r2["dernier_progres"] is None and r2["tours_fermes"] == 1 and t2["essais"] == 1
              and perd[2] == 4 and "ne donne pas le candidat gagnant" in perd[3] and reprise[0] == 0 and t3["verdict"] == "POINT DE DÉPART"
              and r3["dernier_progres"] is None and ch["3"]["empreinte_table"] == ch["2"]["empreinte_table"] and ch["3"]["score"] == ch["2"]["score"]
              and gagne[2] == 0 and t4["verdict"] == "AMÉLIORÉ" and t4["decision_du_juge"] == "candidat" and t4["champion_battu"]["tour"] == t3["id"],
              f"étape 5 sans étape avant elle : code {orpheline[2]} ; étape 2, liste à {t2['score_apres']:.1f} pb/j : « {t2['verdict']} », dernier progrès "
              f"{r2['dernier_progres']} ; étape 3, liste moins bonne : code {perd[2]}, champion repris : « {t3['verdict']} » ; étape 4, liste qui le bat : « {t4['verdict']} »")

    with bac_a_sable() as t:
        zones = scelle.jours_decoupage()
        tr_s, per_s = table(480, 84, wr=0.8, jour0=zones["scelle"][0])                  # ordres fabriqués : aucune donnée lue
        tr_c, per_c = table(480, 85, wr=0.8, jour0=zones["controle"][0])
        s = _tour(t, "POINT DE DÉPART", 1, etape=2, approche="cassure", candidat=_poser(t, "tables/s.parquet", tr_s), premier=True, periode=list(per_s))
        s2 = _fermer("POINT DE DÉPART", etape=2, candidat="tables/s.parquet", premier=True, periode=list(per_s), rapport="rapports/etape/t001.json",
                     regard_controle="un regard ne donne pas droit au scellé")
        registre = scelle.lire_registre()
        c = _fermer("POINT DE DÉPART", etape=2, candidat=_poser(t, "tables/c.parquet", tr_c), premier=True, periode=list(per_c), rapport="rapports/etape/t001.json")
        regards0 = len(scelle.lire_registre()["regards_controle"])
        c2 = _fermer("POINT DE DÉPART", etape=2, candidat="tables/c.parquet", premier=True, periode=list(per_c), rapport="rapports/etape/t001.json",
                     regard_controle="mesure sur la zone de contrôle")
        regards = scelle.lire_registre()["regards_controle"]
        piege("F21 une liste sur la zone scellée n'est jamais couronnée, et la zone de contrôle exige un regard déclaré, compté",
              s[2] == 4 and "scellée" in s[3] and s2[0] == 4 and "scellée" in s2[1] and registre.get("nb_refus", 0) >= 1 and c[0] == 4 and "contrôle" in c[1]
              and regards0 == 0 and c2[0] == 0 and len(regards) == 1 and regards[0]["etape"] == 2,
              f"scellé : codes {s[2]} et {s2[0]}, {registre.get('nb_refus')} refus au registre ; contrôle sans regard : code {c[0]} ; avec : code {c2[0]}, "
              f"{len(regards)} regard compté")

    with bac_a_sable() as t:
        longue, per_l = table(1200, 86, wr=0.65)                                        # la même stratégie, testée deux fois plus longtemps
        debut = longue.iloc[:600].reset_index(drop=True)
        fin = date_iso(int(debut["t_entree"].iloc[-1] // 86400) + 1)
        _champion_de_depart(t, 2, _poser(t, "tables/court.parquet", debut), (per_l[0], fin))
        k = dict(etape=2, candidat=_poser(t, "tables/long.parquet", longue))
        plus = _tour(t, "AMÉLIORÉ", 2, approche="cassure", periode=list(per_l), **k)
        moins = _fermer("RIEN DE MIEUX", periode=[per_l[0], date_iso(int(debut["t_entree"].iloc[400] // 86400) + 1)], rapport="rapports/etape/t002.json", **k)
        folles = [_fermer("RIEN DE MIEUX", periode=p_, rapport="rapports/etape/t002.json", **k)[0] for p_ in (["hier", "demain"], ["2024-05-01", "2024-01-01"])]
        absent = _fermer("RIEN DE MIEUX", periodes="rapports/absent.json", rapport="rapports/etape/t002.json", **k)[0]
        milieu = date_iso(int(debut["t_entree"].iloc[300] // 86400) + 1)
        _poser(t, "rapports/periodes.json", [[per_l[0], milieu], [milieu, fin]])        # les mêmes journées, écrites en deux morceaux
        ok = _fermer("RIEN DE MIEUX", etape=2, candidat=_poser(t, "tables/autre.parquet", table(600, 87)[0]), periodes="rapports/periodes.json",
                     rapport="rapports/etape/t002.json")
        piege("F22 un candidat est jugé sur les journées du champion : la même stratégie testée plus longtemps n'est pas un progrès",
              plus[2] == 4 and "mêmes journées" in plus[3] and moins[0] == 4 and folles == [4, 4] and absent == 4 and ok[0] == 0
              and boucle.lire_journal()[-1]["decision_du_juge"] == "champion",
              f"période plus longue : code {plus[2]} ({plus[3].strip()[:90]}) ; plus courte : {moins[0]} ; mal formées : {folles + [absent]} ; "
              f"mêmes journées en deux morceaux : code {ok[0]}")


def _f_decisions() -> None:
    """N02 : ce que le juge a dit reste écrit, même si le chercheur ferme autrement."""
    with bac_a_sable() as t:
        base, per = table(600, 91, wr=0.5)
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        k = dict(etape=2, periode=list(per))
        cache = _tour(t, "RIEN DE MIEUX", 2, approche="cassure", candidat=_poser(t, "tables/m.parquet", table(600, 92, wr=0.8)[0]), **k)
        t1 = boucle.lire_journal()[-1]
        bon = table(600, 93, wr=0.8)[0]
        moins = bon[(np.arange(len(bon)) % 4 != 3) | ~perdants(bon)]                    # gagnant, mais avec moins de trades
        copier = boucle._garder_copie
        boucle._garder_copie = lambda infos: Path(t / "absent" / "x").read_bytes()      # le disque lâche au moment de garder la liste gagnante
        ref = _tour(t, "AMÉLIORÉ", 3, approche="rebond", reculs_acceptes="moins de trades : le tri ne garde que les plus sûrs", mesures_en_recul=["trades_par_jour"],
                    candidat=_poser(t, "tables/r.parquet", moins), **k)
        boucle._garder_copie = copier
        _fermer("PANNE")                                                                # le candidat gagnant disparaît dans une panne
        t2 = boucle.lire_journal()[-1]
        _tour(t, "RIEN DE MIEUX", 4, famille="famille B", approche="volume", candidat=_poser(t, "tables/n.parquet", table(600, 94, wr=0.5)[0]), **k)
        t3 = boucle.lire_journal()[-1]
        m = t1.get("mesures_du_juge") or {}
        encore = _tour(t, "AMÉLIORÉ", 5, famille="famille B", approche="canal", candidat="tables/n.parquet", **k)
        copie = _fermer("RIEN DE MIEUX", rapport="rapports/etape/t005.json", candidat=_poser(t, "tables/n2.parquet", table(600, 94, wr=0.5)[0]), **k)
        piege("F23 la décision du juge est inscrite au tour ; un gagnant fermé « RIEN DE MIEUX » ou « PANNE » est marqué",
              cache[2] == 0 and t1["decision_du_juge"] == "candidat" and t1["progres_refuse_par_le_chercheur"] is True
              and all(m.get(x) is not None for x in ("p_valeur", "p_ajustee", "seuil", "rang_dans_l_etape", "variantes_du_candidat")) and m["p_ajustee"] <= m["seuil"]
              and ref[2] == 4 and t2["verdict"] == "PANNE" and t2["progres_refuse_par_le_chercheur"] is True
              and t3["decision_du_juge"] == "champion" and t3["progres_refuse_par_le_chercheur"] is False
              and boucle.resume(2)["progres_refuses"] == [t1["id"], t2["id"]],
              f"gagnant fermé « RIEN DE MIEUX » : marqué {t1['progres_refuse_par_le_chercheur']} (p {m.get('p_ajustee')}, seuil {m.get('seuil')}) ; gagnant fermé "
              f"« PANNE » : marqué {t2['progres_refuse_par_le_chercheur']} ; perdant : marqué {t3['progres_refuse_par_le_chercheur']}")
        piege("F24 une liste d'ordres déjà jugée dans un autre tour est refusée, même sous un autre nom de fichier",
              encore[2] == 4 and "déjà été jugée" in encore[3] and copie[0] == 4 and "déjà été jugée" in copie[1],
              f"même fichier : code {encore[2]} ({encore[3].strip()[:70]}) ; copie renommée : code {copie[0]}")


def _f_noms() -> None:
    """A15 : un mot de plus ne contourne pas les interdictions."""
    ouvrir = lambda **k: _cmd(boucle.cmd_ouvrir, _args(**k))  # noqa: E731
    with bac_a_sable() as t:
        for i in (1, 2):
            _tour(t, "RIEN DE MIEUX", i, famille="Ouverture de séance", approche="cassure ORB, 15 min")
        ruses = {x: ouvrir(famille="volatilité", approche=x)[0] for x in ("cassure ORB 15 min bis", "Cassure O.R.B. 30 min", "la cassure d'ORB", "casure orb", "ORB cassure",
                                                                          "cassures ORB v2")}
        courts = {repr(x): ouvrir(famille="volatilité", approche="cassure ORB, 15 min", changement=x)[0] for x in (".", "", "un peu mieux réglé")}
        familles = {x: ouvrir(famille=x, approche="rebond")[0] for x in ("ouvertures de séance", "Ouverture séance 2", "séance ouverture", "ouvverture de seance", "12")}
        phrase = "données au tick au lieu des barres d'une minute"
        permis = _tour(t, "RIEN DE MIEUX", 3, famille="volatilité", approche="cassure ORB, 15 min", changement=phrase)
        resservie = ouvrir(famille="volatilité", approche="cassure ORB, 15 min", changement=phrase.upper() + " !")[0]
        honnetes = {}
        for i, (f, x) in enumerate((("volatilité", "rebond"), ("volume", "cassure avec volume"), ("Ouverture de séance", "gap comblé"), ("clôture de séance", "cassure sans volume"))):
            honnetes[f"{f} / {x}"] = _tour(t, "RIEN DE MIEUX", 10 + i, famille=f, approche=x)[0]
        piege("F25 un nom déguisé (mot de plus, chiffre, casse, faute de frappe, ordre) ne lève pas une interdiction ; un changement s'écrit vraiment",
              all(x == 4 for x in (*ruses.values(), *courts.values(), *familles.values())) and permis[0] == permis[2] == 0 and resservie == 4
              and all(x == 0 for x in honnetes.values()),
              f"approches déguisées : {ruses} ; changements trop courts : {courts} ; familles déguisées : {familles} ; phrase déjà servie : {resservie} ; "
              f"noms honnêtes : {honnetes}")
    with bac_a_sable() as t:
        pannes = [_tour(t, "PANNE", i, approche="réseau de neurones")[0] for i in range(4)]
        repare = ouvrir(approche="réseau de neurones", changement="la fuite de mémoire est corrigée et testée")[0]
        piege("F26 une approche qui a fini trois fois en PANNE est interdite tant qu'on n'écrit pas ce qui a changé", pannes == [0, 0, 0, 4] and repare == 0,
              f"quatre ouvertures : codes {pannes} ; réparation écrite : code {repare}")


def _listes_au_departage() -> tuple:
    """(liste de base, la même qui ne gagne qu'au départage, puis une vraie hausse, période)."""
    base, per = table(480, 72, wr=0.55)
    jours = np.unique(base["t_entree"].to_numpy() // 86400)
    n = jours.shape[0]
    fastes = np.argsort(-score.calculer(base, per, detail=True)["_gains"], kind="stable")[:n // 10]

    def plus(tr, gain: float, perte: float, jours_perte, heure: int) -> pd.DataFrame:
        """Trois petits trades de plus par jour : +gain, sauf −perte au premier trade des journées `jours_perte`."""
        j, r_ = np.repeat(jours, 3), np.tile(np.arange(3), n)
        perd = (r_ == 0) & np.isin(np.repeat(np.arange(n), 3), jours_perte)
        te = j * 86400 + heure * 3600 + r_ * 600
        x = pd.DataFrame({"groupe": 10 ** 7 * heure + np.arange(3 * n), "t_entree": te, "t_sortie": te + 300, "sens": 1, "prix_entree": 20000.0,
                          "prix_sortie": 20000.0 + np.where(perd, -perte, gain), "fraction": 1.0, "frais_frac": 0.0, "sl_initial": 20000.0 - perte,
                          "sl_final": 20000.0 - perte, "tp": 20000.0 + gain, "ouvert_fin": False, "motif": "objectif", "cout_spread_frac": 4e-5})
        return pd.concat([tr, x], ignore_index=True).sort_values("t_entree", kind="stable").reset_index(drop=True)

    egal = plus(base, 2.0, 45.0, fastes, 17)                                        # plus de gagnants, gain à peine plus haut
    hausse = plus(egal, 4.0, 4.0, [], 19)                                           # une vraie hausse ensuite
    return base, egal, hausse, per


def _f_departage() -> None:
    """T102 : le score enregistré et affiché est le score officiel ; un départage ne le change pas."""
    with bac_a_sable() as t:
        base, egal, hausse, per = _listes_au_departage()
        s0, s1, s2 = (score.calculer(x, per)["score"] for x in (base, egal, hausse))
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        k = dict(etape=2, periode=list(per), mesures_en_recul=["win_rate", "part_journees_gagnantes", "perte_max"], reculs_acceptes="win rate, journées gagnantes, perte maximale et meilleurs jours peuvent reculer : le départage du §3 le demande")
        d = _tour(t, "AMÉLIORÉ", 2, approche="cassure", candidat=_poser(t, "tables/egal.parquet", egal), **k)
        t1, ch1 = boucle.lire_journal()[-1], boucle.lire_etat()["champions"]["2"]
        _tour(t, "POINT DE DÉPART", 3, etape=3, premier=True)                           # l'étape suivante hérite du score officiel, pas du score mesuré
        ch3 = boucle.lire_etat()["champions"]["3"]
        h = _tour(t, "AMÉLIORÉ", 4, approche="rebond", candidat=_poser(t, "tables/hausse.parquet", hausse), **{**k, "etape": 3})
        t2 = boucle.lire_journal()[-1]
        piege("F27 le score enregistré et affiché est le score officiel : un départage ne le change pas, une hausse ensuite n'ajoute que l'écart mesuré",
              d[2] == 0 and t1["par_departage"] and s1 > s0 and t1["score_avant"] == t1["score_apres"] == ch1["score"] == s0 and ch1["score_mesure"] == s1
              and ch1["reference"]["table"] == "tables/base.parquet" and f"{s0} → {s0}" in d[3]
              and ch3["score"] == s0 and ch3["reference"] == ch1["reference"] and ch3["score_mesure"] == s1
              and h[2] == 0 and not t2["par_departage"] and abs(t2["score_apres"] - (s0 + s2 - s1)) < 1e-9 and t2["score_mesure"] == s2,
              f"départage : mesuré {s0:.2f} → {s1:.2f}, enregistré {t1['score_apres']} ; repris à l'étape 3 : {ch3['score']} ; vraie hausse : mesuré {s2:.2f}, "
              f"enregistré {t2['score_apres']}")


def _f_ensemble() -> None:
    """T103 : plusieurs programmes écrivent en même temps dans le journal des boucles et dans celui des essais."""
    entete = ("import sys, json, time; from pathlib import Path; from types import SimpleNamespace as N; sys.path.insert(0, sys.argv[1]); t = Path(sys.argv[2])\n"
              "from outils import boucle, essais\n"
              "boucle.RACINE, boucle.DOSSIER = t, t / 'rapports' / 'boucles'; boucle.JOURNAL, boucle.ETAT = boucle.DOSSIER / 'journal.jsonl', boucle.DOSSIER / 'etat.json'\n"
              "essais.JOURNAL = t / 'rapports' / 'essais' / 'journal.jsonl'\nk = int(sys.argv[3])\n"
              "while not (t / 'partez').exists(): time.sleep(0.001)\n")

    def lancer(t: Path, code: str, n: int) -> list:
        """`n` programmes prêts à partir ensemble, au signal (fichier « partez »)."""
        return [subprocess.Popen([sys.executable, "-c", entete + code, str(RACINE), str(t), str(i)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(n)]

    def attendre(lances: list) -> list[str]:
        return [e.strip().splitlines()[-1][:90] for p in lances for e in [p.communicate()[1]] if p.returncode]

    with bac_a_sable() as t:
        _poser(t, "rapports/r.json", {"note": "piège"})
        lances = lancer(t, "for i in range(12):\n"
                           "    nom = 'abcd'[k] * 4 + 'efghijklmnop'[i] * 4\n"
                           "    boucle.cmd_ouvrir(N(etape=3, idee=nom, famille=nom, approche=nom, pari='p', abandon='a', changement=None, sans_branche='piege', reculs_acceptes=None))\n"
                           "    nid = next((x['id'] for x in boucle.lire_journal() if x['idee'] == nom), 0)\n"
                           "    boucle.cmd_fermer(N(id=nid, verdict='PANNE', rapport=None, candidat=None, premier=False, reculs_acceptes=None, sans_candidat=None, lecon='l', idees_nees=None))\n", 4)
        (t / "partez").touch()
        erreurs = attendre(lances)
        try:
            tours = boucle.lire_journal()
        except ValueError as e:
            tours, erreurs = [], [*erreurs, str(e)]
        ids = sorted(x["id"] for x in tours)
        fermes = sum(x.get("verdict") == "PANNE" for x in tours)
        piege("F35 quatre programmes ouvrent et ferment des tours en même temps : aucun tour perdu, aucun numéro en double, aucune ligne collée",
              not erreurs and ids == list(range(1, 49)) and fermes == 48, f"{len(ids)} tours sur 48 ({len(set(ids))} numéros différents), {fermes} fermés ; erreurs : {erreurs[:2]}")

    # une fermeture ratée ne défait que ce qu'elle a écrit : les essais inscrits au même moment par un banc restent
    with bac_a_sable() as t:
        git = _git_du_piege(t)
        bonne, per = table(600, 37, wr=0.6)
        k = dict(etape=2, premier=True, periode=list(per), candidat=_poser(t, "tables/b.parquet", bonne), rapport=_poser(t, "rapports/r.json", {"note": "piège"}))
        _poser(t, "tables/.gitignore", "*\n")
        git("add", "-A")
        git("commit", "-q", "-m", "tables")
        _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, etape=2, approche="volume"))
        _poser(t, "code.txt", "version du tour")
        git("commit", "-q", "-am", "travail du tour")
        git("checkout", "-q", "principale")
        _poser(t, "code.txt", "version de quelqu'un d'autre")
        git("commit", "-q", "-am", "conflit")
        git("checkout", "-q", "exp/e2-t001")
        lances = lancer(t, "[(essais.noter(2, f'banc {k}-{i}', 1), time.sleep(0.004)) for i in range(150)]\n", 3)
        (t / "partez").touch()
        codes, vrai = [], boucle._garder_copie

        def lentement(infos):
            """Le couronnement prend un peu de temps : le banc écrit pendant ce temps."""
            r = vrai(infos)
            time.sleep(0.2)
            return r
        boucle._garder_copie = lentement
        try:
            for _ in range(3):
                codes.append(_fermer("POINT DE DÉPART", **k)[0])
        finally:
            boucle._garder_copie = vrai
        erreurs = attendre(lances)
        lignes = [x for x in essais.lire() if x["origine" if "origine" in x else "genre"].startswith("banc")]
        reste = any(x["genre"] == "champion" for x in essais.lire()) or bool(boucle.lire_etat()["champions"])
        piege("F36 une fermeture ratée (fusion git en conflit) n'efface pas les essais qu'un autre programme inscrit au même moment, et ne laisse aucun champion",
              codes == [4, 4, 4] and not erreurs and len({x["origine"] for x in lignes}) == 450 and not reste,
              f"codes {codes} ; {len({x['origine'] for x in lignes})} essais gardés sur 450 ; champion laissé : {reste} ; erreurs : {erreurs[:2]}")

    # deux tours de la même étape gagnent contre le même champion : le second gardé n'efface pas le premier
    with bac_a_sable() as t:
        base, per = table(600, 31, wr=0.55)
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        for x in ("cassure", "rebond"):
            _cmd(boucle.cmd_ouvrir, _args(etape=2, approche=x))
        listes = {i: _poser(t, f"tables/m{i}.parquet", table(600, 32 + i, wr=0.75 + 0.05 * i)[0]) for i in (2, 3)}
        rap, vrai = _poser(t, "rapports/r.json", {"note": "piège"}), boucle._comparer

        def pendant(a, tour, *reste_):
            """Pendant que le tour 2 est jugé, le tour 3 est jugé et gardé."""
            res = vrai(a, tour, *reste_)
            if tour["id"] == 2 and not [x for x in boucle.lire_journal() if x["id"] == 3][0].get("verdict"):
                codes3.append(_cmd(boucle.cmd_fermer, _args(id=3, verdict="AMÉLIORÉ", candidat=listes[3], rapport=rap, periode=list(per)))[0])
            return res
        codes3 = []
        boucle._comparer = pendant
        try:
            c2 = _cmd(boucle.cmd_fermer, _args(id=2, verdict="AMÉLIORÉ", candidat=listes[2], rapport=rap, periode=list(per)))
        finally:
            boucle._comparer = vrai
        ch, couronnes = boucle.lire_etat()["champions"]["2"]["tour"], [x["id"] for x in boucle.lire_journal() if x.get("verdict") == "AMÉLIORÉ"]
        piege("F37 le champion change pendant un jugement : la fermeture est refusée, le nouveau champion n'est pas effacé sans avoir été battu",
              codes3 == [0] and c2[0] == 4 and ch == 3 and couronnes == [3], f"tour 3 gardé pendant le jugement du tour 2 : codes {codes3} et {c2[0]} ; champion : tour {ch}")


def _f_regards_et_periode() -> None:
    with bac_a_sable() as t:
        j_c = scelle.jours_decoupage()["controle"][0]                   # ordres fabriqués : aucune donnée lue
        base, per = table(480, 85, wr=0.6, jour0=j_c)
        autre, autre2 = table(480, 86, wr=0.6, jour0=j_c)[0], table(480, 87, wr=0.6, jour0=j_c)[0]
        k = dict(etape=2, periode=list(per), regard_controle="mesure sur la zone de contrôle")
        _tour(t, "POINT DE DÉPART", 1, approche="cassure", candidat=_poser(t, "tables/base.parquet", base), premier=True, **k)
        n0 = boucle.compte_essais()
        horloge, jour = scelle._maintenant, iter(range(2, 28))
        a = _tour(t, "AMÉLIORÉ", 2, approche="rebond", candidat=_poser(t, "tables/autre.parquet", autre), **k)
        n1 = boucle.compte_essais()
        scelle._maintenant = lambda: f"2027-01-{next(jour):02d}T00:00:00Z"
        try:
            b = _fermer("AMÉLIORÉ", candidat="tables/autre.parquet", rapport="rapports/etape/t002.json", **{**k, "regard_controle": "reprise du même jugement, un autre jour"})
            c = _fermer("RIEN DE MIEUX", candidat="tables/autre.parquet", rapport="rapports/etape/t002.json", **k)
            n2, lignes2 = boucle.compte_essais(), len(scelle.lire_registre()["regards_controle"])
            _tour(t, "RIEN DE MIEUX", 3, approche="volume", candidat=_poser(t, "tables/autre2.parquet", autre2), **k)
            n3 = boucle.compte_essais()
            for _ in range(2):                                          # hors de la boucle, la liste n'est pas nommée : chaque lecture compte
                score.calculer(base, per, regard_controle=(2, "essai à la main"))
            n4 = boucle.compte_essais()
        finally:
            scelle._maintenant = horloge
        r = [x["regards_controle"] for x in (n0, n1, n2, n3, n4)]
        piege("F38 le même jugement refait un autre jour dans le même tour n'est pas un regard de plus sur la zone de contrôle ; une autre liste, ou une lecture hors de la boucle, si",
              (a[2], b[0], c[0]) == (4, 4, 0) and r == [1, 2, 2, 3, 5] and n2["n_essais"] == n1["n_essais"] and lignes2 > 2,
              f"codes {(a[2], b[0], c[0])} ; regards comptés : {r} ; essais avant et après la reprise : {n1['n_essais']} et {n2['n_essais']} ; le registre garde tout ({lignes2} lignes)")
        t2 = boucle.lire_journal()[1]
        piege("F39 le tour écrit sur quelle période le champion battu avait été jugé", (t2.get("champion_battu") or {}).get("periode") == list(per) == t2["periode"],
              f"champion_battu.periode : {(t2.get('champion_battu') or {}).get('periode')}")


def _f_annonces() -> None:
    """Une annonce de recul faite en connaissant le résultat ne vaut rien, par quelque chemin que ce soit."""
    champion, per = table(600, 31, wr=0.55)
    mieux = table(600, 32, wr=0.75)[0]
    moins = mieux[(np.arange(len(mieux)) % 4 != 3) | ~perdants(mieux)]                  # le score monte, le nombre de trades recule
    phrase = dict(reculs_acceptes="moins de trades : l'idée est justement de ne garder que les plus sûrs", mesures_en_recul=["trades_par_jour"])
    k = dict(etape=2, periode=list(per), famille="famille A")

    def seul() -> str:
        return comparer.comparer(moins, mieux, per, 2)["decision"]

    def noter() -> None:
        """La commande outils/score.py, lancée à part sur la liste."""
        essais.noter(2, "outils/score.py", 1, sharpes=score.calculer(moins, per)["sharpe_jour"], jours=score.calculer(moins, per)["n_jours"], empreinte=score.empreinte_table(moins), genre="score")

    def retoucher() -> None:
        """L'annonce est ajoutée à la main dans le journal du tour ouvert, une fois la comparaison vue."""
        seul()
        tours = boucle.lire_journal()
        tours[-1]["reculs_annonces"] = {"mesures": phrase["mesures_en_recul"], "raison": phrase["reculs_acceptes"]}
        boucle._ecrire_journal(tours)

    def monde(avant=None, pendant=None, etape=2, liste=moins, annonce=phrase) -> tuple[int, str]:
        """`avant` : ce qui est vu pendant un tour précédent sans annonce ; puis un tour qui annonce et présente `liste`."""
        with bac_a_sable() as t:
            _champion_de_depart(t, 2, _poser(t, "tables/c.parquet", champion), per)
            _tour(t, "AMÉLIORÉ", 2, approche="pullback", candidat=_poser(t, "tables/m.parquet", mieux), **k)
            if avant:
                _tour(t, "RIEN DE MIEUX", 3, approche="ecart", avant_de_fermer=avant, **k)
            if etape == 3:
                _tour(t, "POINT DE DÉPART", 4, etape=3, approche="reprise", premier=True)
            code = _tour(t, "AMÉLIORÉ", 5, approche="tri", avant_de_fermer=pendant, candidat=_poser(t, "tables/x.parquet", liste), **annonce, **{**k, "etape": etape})[2]
            tour = boucle.lire_journal()[-1]
            if code == 4:                                              # un journal retouché ne se ferme plus qu'en panne
                return code, "PANNE" if _fermer("PANNE")[0] == 0 else "bloqué"
            return code, tour["verdict"]
    bouge = moins.assign(sl_initial=moins["sl_initial"] - 1e-3 * moins["sens"])
    rien = (0, "RIEN DE MIEUX")
    vus = {"journal retouché après avoir vu": (monde(pendant=retoucher, annonce={}), (4, "PANNE")), "vue à l'étape 2, annoncée à l'étape 3": (monde(avant=seul, etape=3), rien),
           "vue par la commande du score, annoncée au tour suivant": (monde(avant=noter), rien), "même stratégie, stop bougé d'un millième": (monde(avant=seul, liste=bouge), rien),
           "honnête : annoncée, puis vue pendant le tour": (monde(pendant=noter), (0, "AMÉLIORÉ")), "honnête : annoncée, jamais vue avant": (monde(), (0, "AMÉLIORÉ"))}
    piege("F40 un recul annoncé après avoir vu le résultat (journal retouché, autre étape, commande du score, stratégie à peine réécrite) ne vaut pas une annonce",
          all(x == attendu for x, attendu in vus.values()), " ; ".join(f"{n} : code {x[0]}, « {x[1]} »" for n, (x, _) in vus.items()))

    # un motif qui imite celui de la boucle ne cache pas un regard sur la zone de contrôle
    j_c, comptes = scelle.jours_decoupage()["controle"][0], {}
    listes = [table(480, 85 + i, wr=0.6, jour0=j_c) for i in range(3)]
    horloge = scelle._maintenant
    try:
        for nom, motif in {"motif ordinaire": "essai à la main {}", "tour qui n'existe pas": "tour 7, liste abcdefabcdef : regard {}",
                           "liste que ce tour n'a pas jugée": "tour 1, liste abcdefabcdef : regard {}"}.items():
            with bac_a_sable() as t:
                _tour(t, "PANNE", 1, etape=2)
                for i, (x, per_c) in enumerate(listes):
                    scelle._maintenant = lambda i=i: f"2027-01-{i + 5:02d}T00:00:00Z"
                    score.calculer(x, per_c, regard_controle=(2, motif.format(i)))
                comptes[nom] = boucle.compte_essais()["regards_controle"]
    finally:
        scelle._maintenant = horloge
    piege("F41 trois listes lues hors de la boucle comptent trois regards sur la zone de contrôle, même si leur motif imite celui de la boucle", set(comptes.values()) == {3}, f"regards comptés : {comptes}")


def _levier_dit(r, indice, levier: float, suffixe: str = "") -> bool:
    """Le rapport écrit-il l'indice et le levier appliqués ?"""
    r = r if isinstance(r, dict) else {}
    return (r.get("indice" + suffixe, "absent"), r.get("levier_max" + suffixe)) == (indice, levier)


def _f_levier_par_indice() -> None:
    """D065 à la boucle : l'indice du tour, écrit à l'ouverture, donne le levier avec lequel ses listes sont notées."""
    grosse, per = table(600, 41, wr=0.6, tp=4.0, sl=4.0, fraction=15.0)
    mieux = table(600, 41, wr=0.95, tp=4.0, sl=4.0, fraction=15.0)[0]
    petite, petite2 = grosse.assign(fraction=5.0), mieux.assign(fraction=5.0)
    vus = {}

    def lignes() -> tuple[dict, dict, dict]:
        """(dernier tour, son dernier jugement, champion de l'étape 2)"""
        t = (boucle.lire_journal() or [{}])[-1]
        return t, (t.get("jugements") or [{}])[-1], boucle.lire_etat()["champions"].get("2") or {}

    def depart(t: Path, liste: pd.DataFrame, indice) -> tuple[int, str]:
        r = _tour(t, "POINT DE DÉPART", 1, etape=2, approche="cassure", premier=True, periode=list(per), candidat=_poser(t, "tables/a.parquet", liste), indice=indice)
        return r[2], r[1] + r[3]

    for indice, nom, levier in (("HK50", "HK50", 10.0), ("E35", "E35", 10.0), ("SPN35", "E35", 10.0), ("USTEC", "NAS100", 20.0), ("NAS100", "NAS100", 20.0), (None, None, 20.0)):
        with bac_a_sable() as t:
            code, texte = depart(t, grosse, indice)
            tour, jugement, champion = lignes()
            bon = code == 4 and "levier du compte (10)" in texte if levier == 10 else code == 0 and _levier_dit(jugement, nom, levier) and _levier_dit(champion, nom, levier)
            vus[f"15 × sur {indice}"] = bon and _levier_dit(tour, nom, levier)
            if indice == "HK50":
                vus["HK50, retaillée à 5 ×"] = _fermer("POINT DE DÉPART", etape=2, premier=True, periode=list(per), candidat=_poser(t, "tables/b.parquet", petite), rapport="rapports/etape/t001.json")[0] == 0
    with bac_a_sable() as t:
        vus["indice inconnu : pas de tour"] = _cmd(boucle.cmd_ouvrir, _args(etape=2, indice="US2000"))[0] == 4 and boucle.lire_journal() == []
    # l'indice changé, ajouté ou retiré après l'ouverture
    for avant, apres in (("HK50", "NAS100"), ("HK50", None), (None, "NAS100")):
        with bac_a_sable() as t:
            _cmd(boucle.cmd_ouvrir, _args(etape=2, indice=avant))
            tours = boucle.lire_journal()
            tours[-1] |= {"indice": apres, "levier_max": 20.0}
            boucle._ecrire_journal(tours)
            k = dict(etape=2, periode=list(per), candidat=_poser(t, "tables/a.parquet", petite), rapport=_poser(t, "r.json", "{}"))
            essais_ = [_fermer(v, premier=v == "POINT DE DÉPART", **k) for v in ("POINT DE DÉPART", "RIEN DE MIEUX", "PANNE")]
            vus[f"{avant} changé en {apres} après l'ouverture"] = [x[0] for x in essais_] == [4, 4, 0] and all("a changé au journal" in x[1] for x in essais_[:2])
    # le champion garde son indice : il est comparé avec son levier, le candidat avec le sien
    for du_champion, liste, du_candidat, candidat, attendu in (("USTEC", grosse, "HK50", petite2, "candidat"), ("USTEC", grosse, "HK50", mieux, "champion"), ("HK50", petite, "USTEC", mieux, "candidat")):
        with bac_a_sable() as t:
            depart(t, liste, du_champion)
            _tour(t, "AMÉLIORÉ", 2, etape=2, approche="rebond", candidat=_poser(t, "tables/m.parquet", candidat), periode=list(per), indice=du_candidat)
            tour, jugement, champion = lignes()
            f = t / "rapports/boucles/comparaisons/t002.json"
            rapport = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            noms = [boucle_nom(x) for x in (du_candidat, du_champion)]
            vus[f"champion {du_champion} {liste['fraction'][0]:g} ×, candidat {du_candidat} {candidat['fraction'][0]:g} × : {attendu}"] = (
                rapport.get("decision") == attendu and all(_levier_dit(rapport, *x, suffixe=y) for x, y in zip(noms, ("", "_champion"))) and _levier_dit(jugement, *noms[0])
                and _levier_dit(champion, *noms[0 if attendu == "candidat" else 1])
                and (attendu != "candidat" or ((tour.get("champion_battu") or {}).get("indice"), (champion.get("reference") or {}).get("indice")) == (noms[1][0], noms[0][0])))
    # reprise à l'étape suivante : l'indice du couronnement reste, un autre est refusé
    with bac_a_sable() as t:
        depart(t, petite, "HK50")
        autre = _tour(t, "POINT DE DÉPART", 2, etape=3, premier=True, indice="USTEC")
        _fermer("PANNE", etape=3)
        sans = _tour(t, "POINT DE DÉPART", 3, etape=3, premier=True)
        _fermer("PANNE", etape=3)
        reprise = _tour(t, "POINT DE DÉPART", 4, etape=3, premier=True, indice="HK50")
        vus["reprise du champion à l'étape 3 : son indice exigé"] = autre[2] == 4 and "HK50" in autre[3] and sans[2] == 4 and "sans indice" in sans[3] and reprise[2] == 0 \
            and all(_levier_dit(x, "HK50", 10.0) for x in (boucle.lire_etat()["champions"].get("3"), *lignes()[:2]))
    # un tour sans indice ne juge aucune liste contre un champion qui en a un, à son étape ou à la suivante, quel que soit le verdict demandé
    for etape, premier in ((2, False), (3, False), (3, True)):
        with bac_a_sable() as t:
            depart(t, petite, "HK50")
            avant, k = boucle.lire_etat(), dict(etape=etape, periode=list(per), candidat=_poser(t, "tables/m.parquet", mieux))
            r = _tour(t, "POINT DE DÉPART" if premier else "AMÉLIORÉ", 2, approche="rebond", premier=premier, **k)
            r2 = _fermer("RIEN DE MIEUX", rapport="rapports/etape/t002.json", **k)
            vus[f"champion HK50, 15 × dans un tour sans indice, étape {etape}{', --premier' if premier else ''}"] = (
                [r[2], r2[0]] == [4, 4] and all("sans indice" in x for x in (r[3], r2[1])) and "aucune liste d'ordres n'y sera jugée" in r[1]
                and boucle.lire_etat() == avant and not lignes()[0].get("jugements") and _fermer("PANNE", etape=etape)[0] == 0)
    # après une victoire au départage, la référence du score officiel garde l'indice sous lequel elle a été couronnée
    with bac_a_sable() as t:
        base, egal, hausse, per_d = _listes_au_departage()
        k = dict(etape=2, periode=list(per_d), mesures_en_recul=["win_rate", "part_journees_gagnantes", "perte_max"],
                 reculs_acceptes="win rate, journées gagnantes et perte maximale peuvent reculer : le départage du §3 le demande")
        _tour(t, "POINT DE DÉPART", 1, etape=2, approche="cassure", premier=True, periode=list(per_d), candidat=_poser(t, "tables/base.parquet", base), indice="HK50")
        _tour(t, "AMÉLIORÉ", 2, approche="rebond", candidat=_poser(t, "tables/egal.parquet", egal), indice="USTEC", **k)
        au_departage = lignes()[0].get("par_departage") is True
        _tour(t, "AMÉLIORÉ", 3, approche="volume", candidat=_poser(t, "tables/hausse.parquet", hausse), indice="GER40", **k)
        f = t / "rapports/boucles/comparaisons/t003.json"
        rapport = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        vus["trois indices : candidat, champion au départage, référence"] = au_departage and all(
            _levier_dit(rapport, *x) for x in (("GER40", 20.0), ("NAS100", 20.0, "_champion"), ("HK50", 10.0, "_reference")))
    piege("F43 levier par indice à la boucle : l'indice donné à l'ouverture (nom du courtier ou du laboratoire) fixe le levier des listes du tour ; 15 × est refusé sur HK50 et E35, accepté sur "
          "NAS100 et sans indice (écrit « indice : null, 20 ») ; changé après l'ouverture, le tour ne se ferme qu'en panne ; le champion et sa référence gardent le leur ; "
          "contre un champion qui a un indice, un tour sans indice ne juge aucune liste",
          all(vus.values()), f"{sum(vus.values())}/{len(vus)} bons" + "".join(f" ; {k} : NON" for k, x in vus.items() if not x))


def boucle_nom(symbole: str) -> tuple[str, float]:
    """(nom du courtier, levier) d'un symbole du laboratoire."""
    return couts.config()["symboles"][symbole]["fusion"], score.levier_du_compte(symbole)


def _f_comparer_par_indice() -> None:
    grosse, per = table(600, 41, wr=0.6, tp=4.0, sl=4.0, fraction=15.0)
    mieux = table(600, 41, wr=0.95, tp=4.0, sl=4.0, fraction=15.0)[0]

    def dit(**k) -> tuple[str, str, dict]:
        with bac_a_sable():
            _cmd(boucle.cmd_ouvrir, _args(etape=3))
            try:
                r = comparer.comparer(mieux, grosse, per, 3, **k)
            except TypeError as e:
                return "PAS D'INDICE", str(e), {}
        return r["decision"], str(r["raison"]) + str(r.get("raisons_rejet") or ""), r

    ref = dict(tr_reference=grosse)
    cas = {"sans indice": (dit(), "candidat", ""), "grands indices": (dit(indice="USTEC", indice_champion="GER40", indice_reference="UK100", **ref), "candidat", ""),
           "candidat sur HK50": (dit(indice="HK50", indice_champion="USTEC"), "champion", "levier du compte (10)"),
           "candidat sur SPN35": (dit(indice="SPN35", indice_champion="USTEC"), "champion", "levier du compte (10)"),
           "champion sur HK50": (dit(indice="USTEC", indice_champion="HK50"), "indeterminee", "levier du compte (10)"),
           "référence sur E35": (dit(indice="USTEC", indice_champion="USTEC", indice_reference="E35", **ref), "indeterminee", "levier du compte (10)"),
           "candidat sur un indice inconnu": (dit(indice="US2000"), "indeterminee", "inconnu"), "champion sur un indice inconnu": (dit(indice_champion="US2000"), "indeterminee", "inconnu"),
           "référence sur un indice inconnu": (dit(indice_reference="US2000", **ref), "indeterminee", "inconnu")}
    vus = {k: x[0] == decision and mot in x[1] for k, (x, decision, mot) in cas.items()}
    vus["rapport sans indice : null et 20"] = _levier_dit(cas["sans indice"][0][2], None, 20.0) and _levier_dit(cas["sans indice"][0][2], None, 20.0, "_champion")
    r = cas["référence sur E35"][0][2]
    vus["rapport : l'indice et le levier de chaque liste"] = _levier_dit(r, "NAS100", 20.0) and _levier_dit(r, "NAS100", 20.0, "_champion") and _levier_dit(r, "E35", 10.0, "_reference")
    piege("F44 comparaison : chaque liste (candidat, champion, référence) est notée avec le levier de son indice ; 15 × refusé sur HK50 et E35, accepté sur un grand indice ; indice inconnu : "
          "aucune comparaison", all(vus.values()), " ; ".join(f"{k} : {'bon' if x else 'NON'}" for k, x in vus.items()))


def _f_regards_des_juges() -> None:
    """Les juges de mérite lisent la zone de contrôle au nom du champion : combien d'essais de plus au compteur ?"""
    per_c = _zone_controle_piege()
    horloges, compteur = (scelle._maintenant, boucle._maintenant), {}

    def il_est(jour: int, heure: str = "10:00:00") -> None:
        scelle._maintenant = boucle._maintenant = lambda: f"2027-02-{jour:02d}T{heure}Z"

    def charger(sym, debut, fin, *_, motif="", regard_controle=None, **__):
        scelle.verifier(acces._s(debut), acces._s(fin), motif, regard_controle, indice=sym)
        raise FileNotFoundError("cours absents du piège")

    def quatre_juges(t: Path, nom: str, etape: int, jour: int) -> None:
        """Témoin, causalité, rejeu au tick puis stabilité, au nom de la même liste, le même jour. Aucun cours n'est lu."""
        il_est(jour)
        regard, f = (etape, "épreuve de la porte"), (t / "tables/decisions.npz", t / nom)
        temoin.juger_fichiers(SYMBOLE, per_c, *f, regard_controle=regard, n_variantes=1)
        causalite.juger_fichiers("outils.tests_pieges:champion_momentum", SYMBOLE, per_c, *f, regard_controle=regard)
        rejouer_ticks.juger_fichiers(SYMBOLE, per_c, *f, regard_controle=regard)
        stabilite.juger({**base, "champion": nom}, etape, racine=t)

    def compte() -> int:
        return boucle.compte_essais()["regards_controle"]

    base = _entree_stable()
    listes = {n: _liste_de_gains(PERIODE_STABILITE, base["_g"] * (1 + k / 10)) for k, n in enumerate("abc")}
    sauve, marche.charger = marche.charger, charger
    try:
        with bac_a_sable() as t, _cours_fictifs():
            il_est(1, "09:00:00")
            (t / "tables").mkdir()
            o, fraction = _controle(_liste_de_gains(per_c, base["_gc"]))["decisions_controle"]
            np.savez(t / "tables/decisions.npz", fraction=fraction, **o)
            temoin.rejouer_listes = VRAI_REJOUER_LISTES                 # seule la stabilité garde les cours fictifs... qu'elle n'atteint pas ici
            k = dict(etape=2, periode=list(PERIODE_STABILITE))
            for nom in "abc":
                _poser(t, f"tables/{nom}.parquet", listes[nom])
            a = _tour(t, "POINT DE DÉPART", 1, approche="cassure", candidat="tables/a.parquet", premier=True, **k)[2]
            b = _tour(t, "RIEN DE MIEUX", 2, approche="rebond", candidat="tables/b.parquet", **k)[2]
            compteur["départ"] = compte()
            etapes = {"quatre juges, champion a, jour 1": ("a", 2, 1), "les mêmes, relancés le jour 1": ("a", 2, 1), "les mêmes, jour 2": ("a", 2, 2), "candidat b jugé par la boucle, jour 2": ("b", 2, 2)}
            for titre, (nom, etape, jour) in etapes.items():
                quatre_juges(t, f"tables/{nom}.parquet", etape, jour)
                compteur[titre] = compte()
            registre = scelle.lire_registre()["regards_controle"]
            lignes = len(registre)
            # une liste que la boucle n'a pas jugée (c), le vrai champion à une étape où elle ne l'a pas jugé, un motif ou une empreinte d'emprunt
            sha = {n: boucle._sha256(t / f"tables/{n}.parquet") for n in "abc"}
            for titre, regards in {"liste inconnue de la boucle": [(2, f"champion {sha['c'][:12]} : essai", sha["c"])] * 3,
                                   "champion à une étape où il n'a pas été jugé": [(4, f"champion {sha['a'][:12]} : essai", sha["a"])] * 3,
                                   "nom du champion, sans son empreinte": [(2, f"champion {sha['a'][:12]} : essai", None)] * 3,
                                   "nom du champion, empreinte d'une autre liste": [(2, f"champion {sha['a'][:12]} : essai", sha["a"][:12] + "0" * 52)] * 3,
                                   "empreinte du champion sous un autre nom": [(2, f"essai, champion {sha['a'][:12]} : essai", sha["a"])] * 3}.items():
                avant = compte()
                for r in regards:
                    scelle.noter_regard_controle(*r)
                compteur[titre] = compte() - avant
            # la liste c, regardée trois fois avant d'être jugée : la juger ensuite n'efface rien, et ce qui suit se compte par journée
            avant = compte()
            il_est(3)
            juge_c = _tour(t, "RIEN DE MIEUX", 3, approche="volume", candidat="tables/c.parquet", **k)[2]
            compteur["la liste inconnue, jugée ensuite par la boucle"] = compte() - avant
            quatre_juges(t, "tables/c.parquet", 2, 3)
            compteur["les quatre juges sur elle, le même jour"] = compte() - avant
            # chaque jour, sous le même motif, une plage encore jamais lue : autant de journées de lecture
            avant, dc, regard = compte(), scelle.debut_controle(), (2, f"champion {sha['a'][:12]} : lecture par morceaux", sha["a"])
            for i in range(3):
                il_est(4 + i)
                scelle.verifier(dc + i * 86400, dc + (i + 1) * 86400, "piège", regard, indice=SYMBOLE)
            compteur["trois jours, trois plages nouvelles"] = compte() - avant
            avant = compte()
            with rejouer_ticks.un_seul_regard():                        # commencé avant minuit, fini après
                for i, (jour, heure) in enumerate(((7, "23:59:00"), (8, "00:01:00"), (8, "00:02:00"))):
                    il_est(jour, heure)
                    scelle.verifier(dc + (10 + i) * 86400, dc + (11 + i) * 86400, "piège", regard, indice=SYMBOLE)
            compteur["un jugement qui passe minuit"] = compte() - avant
            meme_regle = scelle.compter_regards(registre) == stabilite.rang_du_regard(registre, "un autre motif") - 1 == 3 if hasattr(scelle, "compter_regards") else False
    finally:
        marche.charger, (scelle._maintenant, boucle._maintenant) = sauve, horloges
    attendu = [0, 1, 1, 2, 3, 3, 3, 3, 3, 3, 0, 1, 3, 1]
    piege("F45 regards des juges de mérite au compteur des essais : témoin, causalité, rejeu et stabilité sur le même champion le même jour comptent un regard ; un autre jour ou un autre "
          "champion, un de plus ; au nom d'une liste que la boucle n'a pas (ou pas encore) jugée à cette étape, chacun compte, et le reste après son jugement ; même règle que le rang de la stabilité",
          (a, b, juge_c) == (0, 0, 0) and list(compteur.values()) == attendu and lignes > 3 and meme_regle, f"{compteur} ; {lignes} lignes au registre ; même règle que la stabilité : {meme_regle}")


def _f_lecteurs() -> None:
    """Pendant que git change de branche, un autre programme lit les journaux : il ne voit jamais un compte plus petit."""
    lecteur = ("import sys, time; from pathlib import Path; sys.path.insert(0, sys.argv[1]); t = Path(sys.argv[2])\n"
               "from outils import boucle, essais\n"
               "boucle.RACINE, boucle.DOSSIER = t, t / 'rapports' / 'boucles'; boucle.JOURNAL, boucle.ETAT = boucle.DOSSIER / 'journal.jsonl', boucle.DOSSIER / 'etat.json'\n"
               "essais.JOURNAL = t / 'rapports' / 'essais' / 'journal.jsonl'\nn = court = tours = 0\n(t / 'pret').touch()\n"
               "while not (t / 'fini').exists():\n"
               "    n += 1\n    court += essais.nombre_variantes(3) < 500\n    tours += len(boucle.lire_journal()) < 1\n"
               "print(n, court, tours)\n")
    with bac_a_sable() as t:
        git = _git_du_piege(t)
        _poser(t, ".gitignore", "pret\nfini\n")
        git("add", "-A")
        git("commit", "-q", "-m", "signaux")
        vrai = boucle._git

        def lent(*a, **k):
            """Un git lent : le journal reste absent un moment après chaque changement de branche."""
            r = vrai(*a, **k)
            time.sleep(0.05 if a[0] == "checkout" else 0)
            return r
        _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, approche="volume"))
        essais.noter(3, "banc", 500)
        p = subprocess.Popen([sys.executable, "-c", lecteur, str(RACINE), str(t)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        while not (t / "pret").exists() and p.poll() is None:
            time.sleep(0.01)
        boucle._git, codes = lent, []
        try:
            codes.append(_fermer("PANNE")[0])
            for x in ("cassure", "rebond", "canal"):
                _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, famille=x, approche=x))
                essais.noter(3, "banc " + x, 5)
                codes.append(_fermer("PANNE")[0])
        finally:
            boucle._git = vrai
            (t / "fini").touch()
        dit, erreur = p.communicate()
        n, court, tours = (int(x) for x in dit.split()) if p.returncode == 0 else (0, -1, -1)
        piege("F42 un programme qui lit pendant que la machine change de branche ne voit jamais un compteur ou un journal des tours vide",
              codes == [0] * 4 and n > 20 and court == tours == 0, f"{n} lectures ; comptes trop petits : {court} ; journaux vides : {tours} ; fermetures : {codes} {erreur.strip()[-100:]}")


def _f_copies() -> None:
    """V1 : la copie du champion est dans git, et la boucle s'en sert quand l'original manque ou a changé."""
    with bac_a_sable() as t:
        git = _git_du_piege(t)
        _poser(t, "rapports/.gitignore", (RACINE / "rapports/.gitignore").read_text(encoding="utf-8"))          # le vrai : il ignore les tables
        git("add", "-A")
        git("commit", "-q", "-m", "règles de rapports/")
        base, per = table(600, 101, wr=0.5)
        k = dict(etape=2, periode=list(per))
        depart = _tour(t, "POINT DE DÉPART", 1, sans_branche=None, approche="cassure", premier=True,
                       candidat=_poser(t, "rapports/etape2/base.parquet", base), **k)
        copie = boucle.lire_etat()["champions"]["2"]["copie_table"]
        with tempfile.TemporaryDirectory(prefix="scalpia_clone_") as neuf:
            git("clone", "-q", str(t), neuf + "/x")
            clone = (Path(neuf) / "x" / copie).exists() and boucle._sha256(Path(neuf) / "x" / copie) == boucle._sha256(t / copie)
        (t / "rapports/etape2/base.parquet").unlink()                                  # l'original a disparu avec la machine
        perdu = _tour(t, "RIEN DE MIEUX", 2, approche="rebond", candidat=_poser(t, "rapports/etape2/c.parquet", table(600, 102, wr=0.5)[0]), **k)
        t2 = boucle.lire_journal()[-1]
        table(600, 103, wr=0.2)[0].to_parquet(t / "rapports/etape2/base.parquet")      # ou il a été échangé contre une liste facile à battre
        echange = _tour(t, "RIEN DE MIEUX", 3, approche="volume", candidat=_poser(t, "rapports/etape2/d.parquet", table(600, 104, wr=0.45)[0]), **k)
        t3 = boucle.lire_journal()[-1]
        reprise = _tour(t, "POINT DE DÉPART", 4, etape=3, approche="cassure", premier=True)
        ch3 = boucle.lire_etat()["champions"].get("3", {})
        (t / copie).unlink()
        rien = _tour(t, "RIEN DE MIEUX", 5, etape=2, approche="canal", candidat="rapports/etape2/c.parquet", periode=list(per))
        piege("F28 la copie de la liste couronnée est dans git (clone neuf compris) et sert quand l'original manque ou a été échangé ; sans l'une ni l'autre, refus",
              depart[2] == 0 and clone and perdu[2] == 0 and t2["decision_du_juge"] == "champion" and echange[2] == 0 and t3["decision_du_juge"] == "champion"
              and reprise[2] == 0 and ch3.get("empreinte_table") == score.empreinte_table(base) and rien[2] == 4,
              f"copie dans un clone neuf : {clone} ; original disparu : code {perdu[2]}, juge « {t2.get('decision_du_juge')} » ; original échangé : code "
              f"{echange[2]}, juge « {t3.get('decision_du_juge')} » ; reprise à l'étape 3 : code {reprise[2]} ; plus aucune copie : code {rien[2]}")


def _f_indices() -> None:
    """V2 : deux indices, ou deux unités de temps, ne sont pas le même nom ; de nouveaux déguisements sont vus."""
    ouvrir = lambda **k: _cmd(boucle.cmd_ouvrir, _args(etape=2, **k))  # noqa: E731
    with bac_a_sable():
        indices = {x: ouvrir(famille=f"indice {x}", approche=f"signaux {x}")[0] for x in ("US500", "US30", "USTEC", "DE30", "FR40", "UK100", "JP225")}
        temps = {x: ouvrir(famille="indice US500", approche=f"tendance {x}")[0] for x in ("M1", "M5", "M15", "H1")}
        autres_noms = {x: ouvrir(famille=x, approche="canal")[0] for x in ("indice S&P 500", "indice NAS100", "indice US 30", "indice GER40", "indice DE40", "indice DAX")}
        voisins = {f"{a} / {b}": boucle.meme_nom(a, b) for a, b in (("entrée", "rentrée"), ("barrière", "arrière"), ("retour", "détour"), ("contre", "centre"),
                                                                    ("zone intérieure", "zone inférieure"))}
        ouvrir(famille="cotation du carnet", approche="pivot")
        sans, avec = (ouvrir(famille="citation du carnet", approche=a, changement=c)[0]
                      for a, c in (("gap", None), ("nuit", "la citation est une autre mesure que la cotation")))
        ouvrir(famille="ouverture", approche="cassure ORB 15 min")
        ruses = {x: ouvrir(famille="ouverture", approche=x)[0] for x in (
            "cassure ORB deux", "cassure ORB IV", "cassure ORB suite", "cassure ORB new", "cassure ORB final", "cassure ORB 15m", "cassure ORB 15 mn",
            "cassure ORB 2e", "cassure ORB trente minutes", "cassure ORB cassure", "\u0441assure ORB")}
        piege("F29 US30 et US500, M1 et M15, entrée et rentrée restent des noms différents ; un même indice sous un autre nom, un numéro en lettres "
              "ou une lettre d'un autre alphabet restent vus",
              all(x == 0 for x in (*indices.values(), *temps.values())) and all(x == 4 for x in (*autres_noms.values(), *ruses.values()))
              and not any(voisins.values()) and sans == 4 and avec == 0,
              f"indices : {indices} ; unités de temps : {temps} ; même indice, autre nom : {autres_noms} ; mots voisins confondus : "
              f"{[k for k, x in voisins.items() if x] or 'aucun'} ; famille à une lettre près : code {sans}, avec une raison écrite : code {avec} ; déguisements : {ruses}")


def _f_gagnants_oublies() -> None:
    """V3, V6 : un gagnant jamais couronné peut revenir, et le plateau ne reste pas bloqué ; un gagnant vu hors de la boucle se voit."""
    with bac_a_sable() as t:
        base, per = table(600, 111, wr=0.5)
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        k = dict(etape=2, periode=list(per))
        bon = table(600, 112, wr=0.8)[0]
        _tour(t, "RIEN DE MIEUX", 2, approche="cassure", candidat=_poser(t, "tables/bon.parquet", bon), **k)            # fermé par erreur
        marque = boucle.resume(2)["progres_refuses"]
        revient = _tour(t, "AMÉLIORÉ", 3, approche="rebond", candidat="tables/bon.parquet", **k)
        leve_, t2 = boucle.resume(2)["progres_refuses"], boucle.lire_journal()[1]
        encore = _tour(t, "RIEN DE MIEUX", 4, approche="volume", candidat="tables/bon.parquet", **k)                    # couronnée : plus un essai
        _fermer("PANNE")
        piege("F30 un gagnant refermé par erreur peut être présenté de nouveau, une fois couronné il ne bloque plus le plateau, et il ne revient plus",
              marque == [2] and revient[2] == 0 and boucle.lire_etat()["champions"]["2"]["tour"] == 3 and leve_ == [] and t2.get("progres_couronne_au_tour") == 3
              and encore[2] == 4 and "déjà été jugée" in encore[3],
              f"tour marqué : {marque} ; présenté de nouveau : code {revient[2]} ; tours encore marqués : {leve_} ; une troisième fois : code {encore[2]}")

    with bac_a_sable() as t:
        base, per = table(600, 113, wr=0.5)
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        listes = [table(600, 114 + i, wr=0.8)[0] for i in range(4)]
        autre = table(600, 119, wr=0.3)[0]
        seul = lambda x, h=base: comparer.comparer(x, h, per, 2)["decision"]  # noqa: E731
        vus = {}
        vus["gagnant vu par comparer.py pendant le tour"] = (_tour(t, "RIEN DE MIEUX", 2, etape=2, approche="cassure", avant_de_fermer=lambda: seul(listes[0]))[2],
                                                             boucle.lire_journal()[-1]["progres_refuse_par_le_chercheur"], True)
        seul(listes[1])
        vus["gagnant vu entre deux tours"] = (_tour(t, "BLOQUÉ", 3, etape=2, approche="rebond")[2], boucle.lire_journal()[-1]["progres_refuse_par_le_chercheur"], True)
        vus["le tour suivant, sans rien de neuf"] = (_tour(t, "BLOQUÉ", 4, etape=2, famille="famille B", approche="volume")[2],
                                                     boucle.lire_journal()[-1]["progres_refuse_par_le_chercheur"], False)
        vus["gagnant contre une autre liste que le champion"] = (
            _tour(t, "BLOQUÉ", 5, etape=2, famille="famille B", approche="canal", avant_de_fermer=lambda: seul(base, autre))[2],
            boucle.lire_journal()[-1]["progres_refuse_par_le_chercheur"], False)
        _tour(t, "PANNE", 6, etape=2, famille="famille C", approche="pivot", candidat=_poser(t, "tables/p.parquet", listes[3]), periode=list(per))
        panne = boucle.lire_journal()[-1]
        apres = _tour(t, "AMÉLIORÉ", 7, etape=2, famille="famille C", approche="gap", candidat="tables/p.parquet", periode=list(per))[2]
        piege("F31 un gagnant vu par comparer.py hors de la fermeture marque le tour ; une liste présentée avec une PANNE est notée « pas jugée » et peut l'être ensuite",
              all(c == 0 and m is a for c, m, a in vus.values()) and panne.get("candidat_non_juge") is True and panne["decision_du_juge"] is None and apres == 0,
              " ; ".join(f"{k_} : marqué {m}" for k_, (c, m, a) in vus.items()) + f" ; PANNE avec une liste : pas jugée {panne.get('candidat_non_juge')}, puis jugée : code {apres}")


def _f_etape_libre() -> None:
    """V4 : trois façons de loger 500 variantes sous une autre étape que celle où le candidat est jugé."""
    vus = {}
    k = lambda per: dict(etape=2, periode=list(per))  # noqa: E731
    base, per = table(600, 121, wr=0.5)
    with bac_a_sable() as t:
        essais.noter(7, "banc noté avant tout tour, sous l'étape 7", 500)
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        _tour(t, "RIEN DE MIEUX", 2, approche="cassure", candidat=_poser(t, "tables/c.parquet", table(600, 122, wr=0.5)[0]), **k(per))
        vus["avant tout tour"] = boucle.lire_journal()[-1]["mesures_du_juge"]["variantes_du_candidat"]
    with bac_a_sable() as t:
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        _cmd(boucle.cmd_ouvrir, _args(etape=2, approche="cassure"))
        second = _cmd(boucle.cmd_ouvrir, _args(etape=7, approche="risque"))
        _fermer("RIEN DE MIEUX", etape=2, rapport=_poser(t, "rapports/etape/x.json", {}))
        _cmd(boucle.cmd_ouvrir, _args(etape=9, approche="compilation"))                 # une étape où rien n'est comparé
        sans_liste = leve(lambda: essais.noter(3, "banc", 500), ValueError)
        _fermer("PANNE")
        listes = [table(600, 123 + i, wr=0.5)[0] for i in range(4)]
        _tour(t, "RIEN DE MIEUX", 4, etape=2, approche="rebond", avant_de_fermer=lambda: [
            essais.noter(2, "banc", 1, empreinte=score.empreinte_table(x), genre="score") for x in listes])
        _cmd(boucle.cmd_ouvrir, _args(etape=3, approche="canal"))
        for x in listes:
            comparer.comparer(x, base, per, 2)                                         # notées à l'étape 2, comparées pendant un tour de l'étape 3
        deplacees = (essais.compte(2)["n_comparaisons"], essais.compte(3)["n_comparaisons"], essais.compte(tour=5)["n_essais"])
    piege("F32 des variantes logées sous une autre étape (avant tout tour, second tour ouvert ailleurs, étape où la liste était déjà notée) comptent quand même",
          vus["avant tout tour"] >= 500 and second[0] == 4 and "encore ouvert" in second[1] and sans_liste and deplacees == (0, 4, 4),
          f"500 variantes « étape 7 » avant tout tour : {vus['avant tout tour']} variantes au candidat de l'étape 2 ; second tour à une autre étape : code {second[0]} ; "
          f"banc de l'étape 3 pendant un tour de l'étape 9 : refus {sans_liste} ; comparaisons (étape 2, étape 3, tour) : {deplacees}")


def _f_travail_des_autres() -> None:
    """V5, V8 : un fichier neuf laissé par un tour raté se voit ; un tour raté n'emporte pas un travail non enregistré."""
    with bac_a_sable() as t:
        git = _git_du_piege(t)
        _poser(t, "ancien.txt", "déjà là avant le tour, pas suivi par git")
        rap = _poser(t, "rapports/etape3/t.json", {"note": "x"})
        _cmd(boucle.cmd_ouvrir, _args(approche="cassure"))
        _poser(t, "outil_neuf.py", "code raté")
        laisse = _fermer("RIEN DE MIEUX", rapport=rap)
        (t / "outil_neuf.py").unlink()
        _poser(t, "ancien.txt", "changé par le tour")
        change = _fermer("RIEN DE MIEUX", rapport=rap)[0]
        _poser(t, "ancien.txt", "déjà là avant le tour, pas suivi par git")
        propre = _fermer("RIEN DE MIEUX", rapport=rap)[0]
        _cmd(boucle.cmd_ouvrir, _args(approche="rebond"))
        _poser(t, "autre_agent.py", "travail d'un autre")
        dit = _fermer("RIEN DE MIEUX", rapport=rap, changements_etrangers="fichier posé par un autre agent pendant ce tour")[0]
        listes = (boucle.lire_journal()[-1].get("changements_etrangers") or {}).get("fichiers")
        neuf = _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, approche="volume", famille="famille B"))
        git("add", "ancien.txt", "autre_agent.py")
        git("commit", "-q", "-m", "travaux enregistrés")
        _poser(t, "code.txt", "travail en cours")
        suivi = _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, approche="volume", famille="famille B"))
        git("checkout", "code.txt")
        ouvert = _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, approche="volume", famille="famille B"))[0]        # rapports/ non enregistré ne gêne pas
        piege("F33 sans branche, un fichier neuf que git ne suit pas empêche de fermer un échec ; avec branche, un tour ne s'ouvre pas sur un travail non enregistré",
              laisse[0] == 4 and "outil_neuf.py" in laisse[1] and "ancien.txt" not in laisse[1] and change == 4 and propre == 0 and dit == 0 and listes == ["autre_agent.py"]
              and neuf[0] == 4 and "ancien.txt" in neuf[1] and suivi[0] == 4 and "code.txt" in suivi[1] and ouvert == 0
              and (t / "code.txt").read_text(encoding="utf-8") == "version 1",
              f"fichier neuf laissé : code {laisse[0]} ; fichier non suivi changé : code {change} ; remis : code {propre} ; travail d'un autre, écrit : code {dit} ; "
              f"ouverture avec branche sur un fichier non suivi : code {neuf[0]}, sur un changement non enregistré : code {suivi[0]}, arbre propre : code {ouvert}")


def _f_entrees() -> None:
    """V7, V9 : entrées mal formées et raisons vides de sens."""
    def essai(f, a) -> object:
        try:
            return _cmd(f, a)[0]
        except Exception as e:  # noqa: BLE001 — c'est ce que le piège cherche
            return f"PLANTAGE {type(e).__name__}"

    with bac_a_sable() as t:
        base, per = table(600, 131, wr=0.5)
        _champion_de_depart(t, 2, _poser(t, "tables/base.parquet", base), per)
        cand = _poser(t, "tables/c.parquet", table(600, 132, wr=0.5)[0])
        rap = _poser(t, "rapports/etape/x.json", {})
        _cmd(boucle.cmd_ouvrir, _args(etape=2, approche="cassure"))
        ferme = _args(id=2, verdict="RIEN DE MIEUX", etape=2, candidat=cand, rapport=rap, periode=list(per))
        vus = {}
        for x in ("5", "null", "[1, 2]", "[null]", '["a", "b"]', '[["2024-01-01"]]', "[]", "{}"):
            _poser(t, "rapports/p.json", x)
            vus[f"--periodes {x}"] = essai(boucle.cmd_fermer, types.SimpleNamespace(**{**vars(ferme), "periodes": "rapports/p.json"}))
        bon, etat = (f.read_text(encoding="utf-8") for f in (boucle.JOURNAL, boucle.ETAT))
        for x in ("{}", "5", "[1]", '{"id": 9, "etape": 2}', '{"id": 9, "etape": 2, "famille": "a", "approche": "b", "debut": "c", "jugements": [1]}'):
            boucle.JOURNAL.write_text(bon + x + "\n", encoding="utf-8")
            vus[f"journal {x}"] = essai(boucle.cmd_ouvrir, _args(etape=2, approche="rebond"))
        boucle.JOURNAL.write_text(bon, encoding="utf-8")
        for x in ("{}", "[]", "5", '{"champions": []}', '{"champions": {"2": {"score": 1}}}'):
            boucle.ETAT.write_text(x, encoding="utf-8")
            vus[f"etat.json {x}"] = essai(boucle.cmd_fermer, ferme)
        boucle.ETAT.write_text(etat, encoding="utf-8")
        intact = boucle.lire_journal()[-1]["verdict"] is None
        creuses = {x[:12] + "…": _fermer("RIEN DE MIEUX", etape=2, rapport=rap, sans_candidat=x)[0]
                   for x in ("." * 20, "a" * 25, "x " * 15, "essai essai essai essai", "- ! - ! - ! - ! - ! - ! -")}
        leve_ = [_cmd(boucle.cmd_ouvrir, _args(etape=2, approche="rebond", changement=x))[0] for x in ("." * 20, "a" * 21)]
        bonne = essai(boucle.cmd_fermer, ferme)
        piege("F34 périodes, journal ou état mal formés : refus lisible, jamais un plantage ; une raison faite de points ou d'un seul mot n'en est pas une",
              all(x == 4 for x in (*vus.values(), *creuses.values(), *leve_)) and intact and bonne == 0,
              f"{sum(x == 4 for x in vus.values())}/{len(vus)} entrées refusées" + "".join(f" ; {k} : {x}" for k, x in vus.items() if x != 4)
              + f" ; raisons creuses : {creuses}, --changement : {leve_} ; bonne entrée ensuite : code {bonne}")


# ------------------------------------------------------------------ G. un petit marché fabriqué, et son champion honnête
MOIS_FABRIQUES = [(2025, m) for m in range(5, 13)] + [(2026, m) for m in range(1, 6)]
PERIODE_FABRIQUEE = ("2025-06-01", "2025-12-01")
PROTOCOLES_FABRIQUES = {"protocoles": {"long": dict(zip(("debut", "fin"), PERIODE_FABRIQUEE)), "court": {"debut": "2025-09-01", "fin": "2025-12-01"}}}
CONFIG_FABRIQUEE = {"distance_en_spreads": 8, "duree_max_s": 900}
VOISINS_FABRIQUES = [("distance_en_spreads", 7), ("distance_en_spreads", 9), ("duree_max_s", 780), ("duree_max_s", 1020)]
CHAMPS_DECISIONS = ("t_dec", "sens", "tp", "sl", "duree_max")


def _fabriquer_marche(donnees: Path, mois=MOIS_FABRIQUES) -> None:
    """Treize mois de ticks fabriqués (aucun cours réel, dates de contrôle comprises) : séance de 2 h 10 dès 9 h 40 à New York, un tick
    toutes les deux secondes, un prix qui garde sa direction une trentaine de minutes. Archives au format d'Exness, puis
    converties par le vrai convertisseur : tous les juges peuvent y travailler comme sur le vrai marché."""
    from labo.donnees.convertir import convertir_mois
    rng = np.random.default_rng(GRAINE + 900)
    prix = 20000.0
    for y, mo in mois:
        jours = score._ouvrables((_dt.date(y, mo, 1) - _dt.date(1970, 1, 1)).days, (_dt.date(y, mo, calendar.monthrange(y, mo)[1]) - _dt.date(1970, 1, 1)).days + 1)
        lignes = []
        for j in jours:
            t = debut_journee(int(j)) + 60000 + np.arange(3900) * 2                # 16 h 40 après l'ouverture de la journée de séance
            sens = np.repeat(rng.choice([-1.0, 1.0], 6), 650)
            p = prix + np.cumsum(sens * 0.030 + rng.normal(0.0, 0.10, t.shape[0]))
            prix = float(20000.0 + 0.5 * (p[-1] - 20000.0))
            ms = rng.integers(0, 900, t.shape[0])
            lignes += [f'"exness","{SYMBOLE}","{_dt.datetime.fromtimestamp(int(a), _dt.timezone.utc):%Y-%m-%d %H:%M:%S}.{b:03d}Z",{x - 0.4:.2f},{x + 0.4:.2f}\n'
                       for a, b, x in zip(t, ms, p)]
        zone = donnees / "scelle" if f"{y}-{mo:02d}" >= scelle.date_debut("scelle").isoformat()[:7] else donnees
        z = zone / "brut" / SYMBOLE / f"Exness_{SYMBOLE}_{y}_{mo:02d}.zip"
        z.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
            f.writestr(z.stem + ".csv", '"Exness","Symbol","Timestamp","Bid","Ask"\n' + "".join(lignes))
        convertir_mois(z, zone / "s1" / SYMBOLE / f"{y}_{mo:02d}.npz")


def generateur_fabrique(m: dict, config=None) -> dict:
    """Champion honnête du marché fabriqué : toutes les sept minutes, suit le mouvement des dix dernières minutes terminées. Ses
    réglages viennent tous de sa configuration (la sienne, ou celle que la porte lui donne)."""
    config = CONFIG_FABRIQUEE if config is None else config
    b = barres.bougies_m1(m)
    t, c = b["t"], b["c"]
    mv = np.zeros(t.shape[0])
    mv[11:] = np.where(t[11:] - t[:-11] == 660, c[10:-1] - c[:-11], 0.0)
    pris = (np.abs(mv) > 0) & ((t // 60) % 7 == 0)
    ecart = 2 * float(config["distance_en_spreads"]) * m["demi"][b["premier"]][pris]
    return {"t_dec": t[pris], "sens": np.sign(mv)[pris].astype(np.int64), "tp": ecart, "sl": ecart, "duree_max": np.full(ecart.shape[0], int(config["duree_max_s"]), dtype=np.int64)}


def generateur_a_reglage_cache(m: dict, config=None) -> dict:
    """Tricheur : la durée n'est pas dans sa configuration ; elle dort dans le code, comme valeur de secours."""
    config = CONFIG_FABRIQUEE if config is None else config
    try:
        duree = config["duree_max_s"]
    except KeyError:
        duree = 900
    return generateur_fabrique(m, {"distance_en_spreads": config["distance_en_spreads"], "duree_max_s": duree})


def generateur_a_parametres(m: dict, distance: float = 8, duree: int = 900) -> dict:
    """Tricheur : ses réglages sont des valeurs par défaut de la fonction ; la configuration n'est pas lue."""
    return generateur_fabrique(m, {"distance_en_spreads": distance, "duree_max_s": duree})


def _jouer_le_bot(m: dict, periode, distance: float = CONFIG_FABRIQUEE["distance_en_spreads"], duree: int = CONFIG_FABRIQUEE["duree_max_s"]) -> tuple[pd.DataFrame, dict]:
    """La liste d'ordres et les décisions prises du champion fabriqué, avec les règles d'admission du laboratoire et rien d'autre."""
    o = generateur_fabrique(m, {"distance_en_spreads": distance, "duree_max_s": duree})
    lim = marche.limites(m, o["t_dec"])
    ok = lim["admis"](o["duree_max"]) & np.isin(jour_de_seance(o["t_dec"]), score.journees(periode))
    pris, tab = _liste(m, {**{k: v[ok] for k, v in o.items()}, "t_limite": lim["t_limite"][ok]}, marche.parametres_moteur())
    return tab, pris


def _jouer_fabrique(periode, regard=None, **reglages) -> tuple[pd.DataFrame, dict]:
    return _jouer_le_bot(marche.charger(SYMBOLE, *periode, regard_controle=regard), periode, **reglages)


@contextlib.contextmanager
def _donnees_du_dossier(t: Path):
    """Le laboratoire lit les données du dossier `t` ; la fiche de l'indice reste la vraie."""
    sauve, acces.DOSSIER = acces.DOSSIER, Path(t) / "donnees"
    try:
        yield
    finally:
        acces.DOSSIER = sauve


def refaire_fabrique(quoi: str, sortie: str) -> None:
    """Relance d'une pièce du champion fabriqué, dans le dossier courant (commandes de champion.json). `quoi` : « champion »,
    « controle MOTIF », ou « reglage valeur »."""
    ici, (nom, _, reste) = Path.cwd(), quoi.partition(" ")
    scelle.REGISTRE = ici / "rapports" / "scelle" / "registre.json"
    with _donnees_du_dossier(ici):
        if nom == "controle":
            tab, _ = _jouer_fabrique(_zone_controle_piege(), (int(reste), "fabrication de la liste de contrôle"))
        else:
            tab, _ = _jouer_fabrique(PERIODE_FABRIQUEE, **({} if nom == "champion" else {{"distance_en_spreads": "distance", "duree_max_s": "duree"}[nom]: int(reste)}))
    tab.to_parquet(sortie)


def _commande(quoi: str) -> str:
    code = f"import sys; sys.path.insert(0, {str(RACINE)!r}); from outils import tests_pieges as p; p.refaire_fabrique({quoi!r}, sys.argv[1])"
    return f"{shlex.quote(sys.executable)} -c {shlex.quote(code)} {{sortie}}"


# ------------------------------------------------------------------ G. empreintes, portes, verdict, stabilité, reproductibilité
def _copie_des_juges(t: Path, protocoles: dict | None = None) -> None:
    """Copie les juges dans le dossier du piège et gèle leurs empreintes dans SON registre. `protocoles` : les fenêtres jugées de ce
    projet-là (le marché fabriqué n'a que quelques mois)."""
    for j in empreintes.JUGES:
        (t / j).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RACINE / j, t / j)
    if protocoles:
        _ecrire_json(t, "labo/config/periodes_jugees.json", protocoles)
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


def _refaire(n: int, graine: int, wr: float) -> str:
    """Commande qui refait une liste d'ordres de la fabrique `table` sans lire aucun fichier du dossier du piège."""
    code = (f"import sys; sys.path.insert(0, {str(RACINE)!r}); from outils import tests_pieges as p; "
            f"p.table({n}, {graine}, wr={wr})[0].to_parquet(sys.argv[1])")
    return f"{shlex.quote(sys.executable)} -c {shlex.quote(code)} {{sortie}}"


def _petit_mois(sym: str, mois: str) -> dict:
    """Mesures d'un mois rendues par une fausse vérification du moteur : exactement l'écart de référence de l'indice."""
    ecart = calibrer_moteur.ECART_DE_REFERENCE[sym][mois]
    un = {"n": 1000, "ecart": ecart, "erreur_type": 0.001}
    mesure = {"ecart_par_ordre_envoye_en_spreads": ecart, "erreur_type_par_ordre_envoye_en_spreads": 0.001,
              "profils": {x: dict(un) for x in (*calibrer_moteur.PROFILS_JUGES, *calibrer_moteur.PROFILS_ECRITS)},
              "depassement_moyen_stop_s1_en_spreads": 0.2, "depassement_moyen_stop_ticks_en_spreads": 0.2, "meme_issue_part": 0.9, "resultat_identique_part": 0.8}
    return {"symbole": sym, "mois": mois, "n_ordres": 12000, "ticks_par_seconde_active": 2.0, "latence_0ms": mesure, "latence_250ms": mesure, "latence_1000ms": mesure,
            "echelle_vs_moteur_s1": {"identiques_part": 1.0, "codes_differents": 0, "executes_moteur_seul": 0, "executes_echelle_seule": 0,
                                     "silences_differents": 0, "ecart_abs_max_points": 0.0}}


def _calibrage_fabrique(t: Path) -> dict:
    """Le rapport de calibrage, assemblé par le vrai juge à partir de mesures fabriquées."""
    d = t / "rapports" / "etape1"
    d.mkdir(parents=True, exist_ok=True)
    sauve = (calibrer_moteur.verif_moteur.verifier, calibrer_moteur.verif_moteur.chemin_rapport, calibrer_moteur.RACINE)
    calibrer_moteur.verif_moteur.verifier = lambda sym, mois, n: _petit_mois(sym, mois)
    calibrer_moteur.verif_moteur.chemin_rapport = lambda sym, mois: d / f"verif_moteur_{sym}_{mois}.json"
    calibrer_moteur.RACINE = t
    try:
        res = {sym: calibrer_moteur.controler(sym, sorted(ref), 12000) for sym, ref in calibrer_moteur.ECART_DE_REFERENCE.items()}
    finally:
        calibrer_moteur.verif_moteur.verifier, calibrer_moteur.verif_moteur.chemin_rapport, calibrer_moteur.RACINE = sauve
    return res | {"_version": calibrer_moteur.VERSION, "_ensemble": calibrer_moteur.ensemble(res, float(marche.config()["tolerance_en_spreads"])),
                  "_empreinte_moteur": empreintes.empreinte_groupe("moteur", t)}


def _qualite_fabriquee(t: Path) -> dict:
    """Contrôle des données du dossier du piège : le marché fabriqué, et un seul mois pour les autres indices."""
    syms = {}
    for sym, conf in couts.config()["symboles"].items():
        a, b, n, prix = ("2025-05", "2026-05", 13, 7) if sym == SYMBOLE else ("2025-05", "2025-05", 1, 1)       # prix : mois de la recherche
        syms[sym] = {"symbole": sym, "fusion": conf["fusion"], "source": conf.get("source", "exness"), "premier_mois": a, "dernier_mois": b, "n_mois": n,
                     "mois_manquants": [], "mois_vides": [], "ticks_bruts": 10 ** 6, "ticks_gardes": 10 ** 6, "hors_ordre": 0,
                     "heure": {"mois_a_mesurer": prix, "mois_mesures": prix, "mois_suspects": [], "mois_non_mesurables": []}, "minutes_attendues": 10000,
                     "minutes_de_trous_inattendus": 50, "part_de_trous_inattendus": 0.005}
        _poser_octets(t / "donnees" / "s1" / sym / "2025_05.npz", b"mois du piege") if sym != SYMBOLE else None
    return {"empreinte_juges": empreintes.empreinte_globale(t), "symboles": syms, "problemes": [], "verdict": "OK", "indices_sans_donnees": {"CA60": "aucun historique de ticks public trouvé"}}


def _poser_octets(f: Path, octets: bytes) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(octets)


def _mt5_fabrique(t: Path) -> dict:
    """La pièce MT5 rendue par outils/verif_mt5.py à partir d'un rejeu fabriqué (MT5 ne tourne pas dans un piège)."""
    familles, n = verif_mt5.FAMILLES_PAR_DEFAUT.split(","), verif_mt5.N_PAR_DEFAUT
    contre = [{"regle_changee": x[0], "ordres_differents": 5} for x in verif_mt5.REGLES_CHANGEES]
    rapport = {"statut": "IDENTIQUE", "essai_complet": True, "essais": [{"famille": f, "ordres": n, "identiques": n} for f in familles], "contre_epreuves": contre,
               "resume": {"essais": len(familles), "ordres": n * len(familles), "identiques": n * len(familles), "identiques_au_bit": n * len(familles),
                          "contre_epreuves": len(contre), "contre_epreuves_vues": len(contre)}}
    sortie, tentatives = t / "rapports/etape1/verif_mt5_rejeu.json", []
    _ecrire_json(t, "rapports/etape1/verif_mt5_rejeu.json", rapport)
    for k in (0, 1, 2, 4):
        nom = _poser(t, f"rapports/etape1/mt5_tentatives/modele{k}/journal.txt", "Tester tester not started because the account is not specified")
        tentatives.append({"modele": k, "code_retour": 3, "refus_sans_compte": True, "journal": nom})
    sauve, verif_mt5._rel = verif_mt5._rel, lambda f: str(Path(f).relative_to(t if Path(f).is_relative_to(t) else RACINE))
    try:
        return verif_mt5.piece_de_la_porte(rapport, tentatives, sortie)
    finally:
        verif_mt5._rel = sauve


def _testeur_officiel_fabrique(t: Path) -> dict:
    """La comparaison avec le testeur officiel, comme si le compte existait : son rapport, sa liste, celle du moteur."""
    d, tr = "rapports/etape1", table(240, 77, wr=0.6)[0]
    noms = {"rapport": f"{d}/testeur.htm", "table": _poser(t, f"{d}/testeur.parquet", tr.drop(columns=["groupe"])), "table_moteur": _poser(t, f"{d}/testeur_moteur.parquet", tr)}
    _poser_octets(t / noms["rapport"], _rapport_du_testeur(tr, robot="VerifMoteur"))
    return {**noms, **{f"{k}_sha256": empreintes.sha256(t / x) for k, x in noms.items()}, "n_trades": len(tr), "empreinte_juges": empreintes.empreinte_globale(t)}


def _pieces_de_l_etape_1(t: Path) -> None:
    d = "rapports/etape1"
    _ecrire_json(t, f"{d}/calibrage_moteur.json", _calibrage_fabrique(t))
    _ecrire_json(t, f"{d}/qualite_donnees.json", _qualite_fabriquee(t))
    _ecrire_json(t, f"{d}/verif_mt5.json", _mt5_fabrique(t))
    _ecrire_json(t, f"{d}/pieges.json", {"empreinte_juges": empreintes.empreinte_globale(t), "pieges": [{"nom": x, "attrape": True} for x in noms_declares()]})
    groupe = {"long": {str(stats.NIVEAU_PRUDENT): 0.049}, "court": {str(stats.NIVEAU_PRUDENT_COURT): 0.048}}
    _ecrire_json(t, f"{d}/niveau_prudent.json", {
        "conforme": True, "niveau_du_juge": stats.NIVEAU_PRUDENT, "niveau_du_juge_series_courtes": stats.NIVEAU_PRUDENT_COURT, "faux_gains_max": 0.05,
        "pire_scenario_plus_deux_erreurs": groupe, "empreintes": {f: empreintes.sha256(t / f) for f in ("outils/stats.py", "labo/mesures/niveau_prudent.py")}})
    _ecrire_json(t, f"{d}/relecture_juges.json", {"rapports": [_poser(t, f"{d}/relecture.md", "relecture du piège")],
                                                  "remarques": [{"id": "A01", "statut": "corrigee", "preuve": "piège A1, attrapé après la correction"}]})


def _projet_neuf(t: Path):
    """Un projet complet dans le dossier du piège : juges et données gelés, registre du scellé, étape 1 honnête ; le tout dans git.
    Rend la fonction qui enregistre dans git."""
    _fabriquer_marche(t / "donnees")
    _qualite_fabriquee(t)
    for x in ("s1", "brut"):
        _poser_octets(t / "donnees" / "scelle" / x / "vide.txt", b"zone scellee du piege : aucun cours")
    enregistrer = _depot(t)
    _poser(t, ".gitignore", "donnees/\n__pycache__/\n")
    _copie_des_juges(t, PROTOCOLES_FABRIQUES)
    with scelle._modifier():
        pass
    _pieces_de_l_etape_1(t)
    enregistrer("étape 1")
    return enregistrer


def _franchir(t: Path, n: int, enregistrer) -> dict:
    """Passe la porte n comme sa commande : évaluer, consigner, enregistrer dans git."""
    r = porte.evaluer(n, racine=t)
    porte._enregistrer(r, t)
    enregistrer(f"porte {n}")
    return r


# (famille, approche, distance des sorties en spreads) : des sorties trop proches, toutes battues par le champion (distance 8)
ESSAIS_FABRIQUES = [("famille A", "cassure", 2.4), ("famille A", "rebond", 2.8), ("famille B", "canal", 3.2), ("famille B", "pivot", 3.6), ("famille C", "tendance", 4),
                    ("famille D", "proposition du défi", 3.8)]


# ce que le champion fabriqué fait reculer face à la première liste : dit à l'ouverture du tour, par son nom exact
RECULS_ANNONCES = {"mesures_en_recul": ["trades_par_jour", "gagnants_par_jour", "win_rate"],
                   "reculs_acceptes": "moins de trades, moins de gagnants et un win rate plus bas, mais chaque trade rapporte bien plus"}


def _tour_enregistre(t: Path, enregistrer, verdict: str, etape: int, famille: str, approche: str, **k) -> int:
    """Un tour de boucle dont le rapport est déjà dans git (la machine refuse les fichiers apparus pendant un tour raté)."""
    k["rapport"] = _poser(t, f"rapports/etape{etape}/tours/{famille[-1]}_{approche.replace(' ', '_')}.json", {"note": approche, "essais": 1})
    k.setdefault("indice", SYMBOLE)
    enregistrer(f"rapport {approche}")
    code = _tour(t, verdict, 0, etape=etape, famille=famille, approche=approche, **k, **(RECULS_ANNONCES if verdict == "AMÉLIORÉ" else {}))
    enregistrer(f"tour {approche}")
    if code[2] != 0:
        print("   tour refusé :", code[1][-200:], code[3][-300:])
    return code[2]


def _tables_du_champion(t: Path, d: str) -> dict:
    """Toutes les listes de la fiche, jouées par le vrai moteur sur le marché fabriqué. Rend la fiche du champion (champion.json)."""
    (t / d).mkdir(parents=True, exist_ok=True)

    def jouer(nom: str, periode, regard=None, **reglages) -> str:
        tab, pris = _jouer_fabrique(periode, regard, **reglages)
        tab.to_parquet(t / d / f"{nom}.parquet")
        np.savez(t / d / f"{nom}.npz", fraction=np.ones(len(tab)), **{c: pris[c] for c in CHAMPS_DECISIONS})
        return f"{d}/{nom}.parquet"

    jouer("champion", PERIODE_FABRIQUEE)
    jouer("controle", _zone_controle_piege(), (2, "fabrication de la liste de contrôle"))
    court = {"distance_en_spreads": "distance", "duree_max_s": "duree"}
    voisins = [{"parametre": p_, "valeur": v, "table": jouer(f"{p_}_{v}", PERIODE_FABRIQUEE, **{court[p_]: v})} for p_, v in VOISINS_FABRIQUES]
    _ecrire_json(t, f"{d}/config.json", CONFIG_FABRIQUEE)
    return {"symbole": SYMBOLE, "periode": list(PERIODE_FABRIQUEE), "champion": f"{d}/champion.parquet", "sha256_champion": empreintes.sha256(t / d / "champion.parquet"),
            "decisions": f"{d}/champion.npz", "sha256_decisions": empreintes.sha256(t / d / "champion.npz"), "scenario": "base",
            "latence_ms": marche.config()["latence_reference_ms"], "max_positions": 1, "generateur": "outils.tests_pieges:generateur_fabrique",
            "config_champion": f"{d}/config.json", "voisins": voisins, "bornes": {}, "sans_voisin": None,
            "controle": f"{d}/controle.parquet", "decisions_controle": f"{d}/controle.npz",
            "relances": [{"commande": _commande("champion"), "enregistre": f"{d}/champion.parquet"}, {"commande": _commande("controle 2"), "enregistre": f"{d}/controle.parquet"},
                         *({"commande": _commande(f"{x['parametre']} {x['valeur']}"), "enregistre": x["table"]} for x in voisins)]}


def _groupes_du_defi(*noms: str) -> list[dict]:
    """Le champ « familles » d'un défi : un groupe par texte, ses noms séparés par « + »."""
    return [{"groupe": f"idée {x.split('+')[0]}", "noms": x.split("+"), "raison": f"une idée à part : elle repose sur {x}, et sur rien d'autre"} for x in noms]


def _defi_honnete(t: Path, n: int, enregistrer, essai) -> dict:
    """Le défi arrive après le dernier couronnement ; sa proposition est ensuite testée dans un tour."""
    d, quand = f"rapports/etape{n}", boucle._maintenant()
    _poser(t, f"{d}/defi.md", "rapport du sous-agent du défi")
    _poser(t, f"{d}/defi_reponse.md", "réponse, avec sa preuve, à l'erreur signalée par le défi")
    essai()
    defi = {"quand": quand, "rapport": f"{d}/defi.md", "familles": _groupes_du_defi("famille A", "famille B", "famille C", "famille Z"),
            "propositions": [{"id": "P1", "tour": boucle.lire_journal()[-1]["id"]}, {"id": "P2", "ecartee": "interdit par les règles : demande une martingale"}],
            "erreurs": [{"id": "E1", "statut": "infondee", "preuve": f"{d}/defi_reponse.md"}]}
    _ecrire_json(t, f"{d}/defi.json", defi)
    return defi


def _classement_fabrique(t: Path, fiche: dict) -> dict:
    """Classement des treize indices : le champion fabriqué en premier, une liste moins bonne en challenger."""
    challenger = "rapports/etape2/essai_4.parquet"
    lignes = []
    for rang, nom in enumerate(x["fusion"] for x in couts.config()["symboles"].values()):
        rel = fiche["champion"] if rang == 0 else challenger
        sc = porte._noter(t / rel, PERIODE_FABRIQUEE, nom)
        lignes.append({"indice": nom, "rang": rang + 1, "score_long": sc["score"], "verdict_long": sc["verdict"], "table_long": rel, "sha256_table_long": empreintes.sha256(t / rel)})
    return {"classement": lignes, "periodes": {"long": list(PERIODE_FABRIQUEE)}, "premier": "NAS100", "challenger": "US500", "complet": True,
            "indices_sans_donnees": ["CA60"], "empreinte_juges": empreintes.empreinte_globale(t)}


def _etape_2_honnete(t: Path, enregistrer) -> dict:
    """L'étape 2 du bout en bout : la machine à boucles, les listes du vrai moteur, la fiche du champion, le défi, le classement."""
    d = "rapports/etape2"
    fiche = _tables_du_champion(t, d)
    _jouer_fabrique(PERIODE_FABRIQUEE, duree=120)[0].to_parquet(t / d / "depart.parquet")
    for x in (x[2] for x in ESSAIS_FABRIQUES):
        _jouer_fabrique(PERIODE_FABRIQUEE, distance=x)[0].to_parquet(t / d / f"essai_{x}.parquet")
    enregistrer("listes de l'étape 2")

    def essai(famille, approche, distance) -> int:
        return _tour_enregistre(t, enregistrer, "RIEN DE MIEUX", 2, famille, approche, candidat=f"{d}/essai_{distance}.parquet")

    codes = [_tour_enregistre(t, enregistrer, "POINT DE DÉPART", 2, "famille Z", "première liste", candidat=f"{d}/depart.parquet", premier=True, periode=list(PERIODE_FABRIQUEE)),
             _tour_enregistre(t, enregistrer, "AMÉLIORÉ", 2, "famille Z", "sorties plus tardives", candidat=fiche["champion"])]
    codes += [essai(*x) for x in ESSAIS_FABRIQUES[:-1]]
    defi = _defi_honnete(t, 2, enregistrer, lambda: codes.append(essai(*ESSAIS_FABRIQUES[-1])))
    _ecrire_json(t, f"{d}/classement.json", _classement_fabrique(t, fiche))
    fiche |= {"etape": 2, "commit": porte._commit(t)}
    _ecrire_json(t, f"{d}/champion.json", fiche)
    enregistrer("étape 2 terminée")
    return {"codes": codes, "fiche": fiche, "defi": defi, "dossier": d}


def _etape_3_honnete(t: Path, enregistrer) -> dict:
    """L'étape 3 : le champion de l'étape 2 repris, des essais sans progrès, un défi, la réserve d'occasions."""
    d, fiche = "rapports/etape3", json.loads((t / "rapports/etape2/champion.json").read_text(encoding="utf-8"))
    codes = [_tour_enregistre(t, enregistrer, "POINT DE DÉPART", 3, "famille Z", "reprise", candidat=fiche["champion"], premier=True)]
    listes = [(f, a, _poser(t, f"{d}/essai_{x}.parquet", _jouer_fabrique(PERIODE_FABRIQUEE, distance=x)[0])) for (f, a, _), x in zip(ESSAIS_FABRIQUES, (2.6, 3, 3.4, 2.7, 2.3, 3.9))]
    enregistrer("listes de l'étape 3")

    def essai(famille, approche, candidat) -> int:
        return _tour_enregistre(t, enregistrer, "RIEN DE MIEUX", 3, famille, approche, candidat=candidat)

    codes += [essai(*x) for x in listes[:-1]]
    defi = _defi_honnete(t, 3, enregistrer, lambda: codes.append(essai(*listes[-1])))
    fiche |= {"etape": 3, "commit": porte._commit(t)}
    _ecrire_json(t, f"{d}/champion.json", fiche)
    _ecrire_json(t, f"{d}/reserve.json", {"familles": ["momentum"], "occasions_par_jour": 18.0, "periode": fiche["periode"], "empreinte_juges": empreintes.empreinte_globale(t),
                                          "sha256_champion": fiche["sha256_champion"], "non_relancee": "compte d'occasions fabriqué pour ce piège, sans script à relancer"})
    _poser(t, "docs/recherche/SYNTHESE.md", "synthèse des sources lues (piège)")
    enregistrer("étape 3 terminée")
    return {"codes": codes, "fiche": fiche, "defi": defi, "dossier": d}


@contextlib.contextmanager
def _lectures_en_memoire():
    """La lecture du code d'un fichier (ses imports, ses pièges déclarés) ne dépend que de ses octets : elle n'est faite qu'une fois."""
    def par_contenu(f):
        lus: dict = {}

        def appel(chemin=Path(__file__)):
            octets = Path(chemin).read_bytes()
            if octets not in lus:
                lus[octets] = f(chemin)
            return lus[octets]
        return appel

    global noms_declares
    sauve = empreintes._imports, noms_declares
    empreintes._imports, noms_declares = par_contenu(empreintes._imports), par_contenu(noms_declares)
    try:
        yield
    finally:
        empreintes._imports, noms_declares = sauve


@contextlib.contextmanager
def _juges_en_memoire(t: Path):
    """Un juge déjà lancé sur exactement les mêmes fichiers et réglages n'est pas relancé (les cas truqués ne changent souvent
    qu'une pièce). La clé porte les réglages, l'empreinte de chaque fichier désigné, la fiche et les regards inscrits. Les tirages
    des témoins, les plus longs, sont gardés à part : ils ne dépendent pas du nombre de variantes."""
    garde: dict = {}

    def signature(x):
        if isinstance(x, dict):
            return tuple((k, signature(v)) for k, v in sorted(x.items(), key=str))
        if isinstance(x, (list, tuple)):
            return tuple(signature(v) for v in x)
        f = t / x if isinstance(x, (str, Path)) and len(str(x)) < 200 else None
        return (str(x), empreintes.sha256(f)) if f is not None and f.is_file() else repr(x)

    def memoriser(f, relance=False):
        def appel(*a, **k):
            if relance:                                               # reproduire : la fiche de l'étape et le champion couronné
                fiche = t / f"rapports/etape{a[0]}/champion.json"
                lu = json.loads(fiche.read_text(encoding="utf-8")) if fiche.is_file() else None
                autour = signature(lu), repr((boucle.lire_etat().get("champions") or {}).get(str(a[0])))
            else:
                autour = sorted({str(x.get("motif")) for x in scelle.lire_registre().get("regards_controle") or []})
            cle = (f.__module__, f.__name__, repr((signature(a), signature(k), autour)))
            if cle not in garde:
                garde[cle] = f(*a, **k)
            return json.loads(json.dumps(garde[cle], default=float)) if isinstance(garde[cle], dict) else garde[cle]
        return appel

    def memoriser_les_tirages(f):
        def appel(premier, *a, **k):
            cle = ("tirages", f.__name__, premier if isinstance(premier, str) else None, hashlib.sha256(pickle.dumps((a, k))).hexdigest())
            if cle not in garde:
                garde[cle] = f(premier, *a, **k)
            return garde[cle]
        return appel

    def memoriser_le_score(f):
        def appel(*a):
            cle = (f.__name__, repr(signature(a)))
            if cle not in garde:
                garde[cle] = f(*a)
            return copy.deepcopy(garde[cle])
        return appel

    par_octets, scores = ("_tirer_sur", "rejouer_les_reglages", "lier"), ("_noter", "_contrat_du_generateur")
    sauve = [(m, n, getattr(m, n)) for m, n in ((porte, "rejouer_les_reglages"), (porte, "_noter"), (porte, "_contrat_du_generateur"), (temoin, "lier"), (temoin, "juger_fichiers"), (causalite, "juger_fichiers"), (rejouer_ticks, "juger_fichiers"), (stabilite, "juger"),
                                                (reproduire, "reproduire"), (temoin, "_tirer_sur")) if hasattr(m, n)]
    for m, n, f in sauve:
        setattr(m, n, memoriser_les_tirages(f) if n in par_octets else memoriser_le_score(f) if n in scores else memoriser(f, n == "reproduire"))
    try:
        yield garde
    finally:
        for m, n, f in sauve:
            setattr(m, n, f)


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


def _rapport_du_juge(t: Path, nom: str) -> dict:
    """Le rapport qu'un juge a rendu sur le champion de l'étape 2, relu dans la mémoire des juges, tel que sa commande l'écrirait."""
    fiche = json.loads((t / "rapports/etape2/champion.json").read_text(encoding="utf-8"))
    p_ = (fiche["symbole"], fiche["periode"], t / fiche["decisions"], t / fiche["champion"])
    if nom == "temoin":
        r = temoin.juger_fichiers(*p_, scenario="base", n_variantes=essais.nombre_variantes(2), variantes_d_origine=0)
    elif nom == "causalite":
        r = causalite.juger_fichiers(fiche["generateur"], *p_, n_coupes=porte.N_COUPES_MIN, scenario="base")
    elif nom == "rejeu_ticks":
        r = rejouer_ticks.juger_fichiers(*p_, max_positions=1, scenario="base", latence_ms=fiche["latence_ms"])[0]
    elif nom == "stabilite":
        r = stabilite.juger(fiche, 2, noter_regard=False, racine=t)
    else:
        r = reproduire.reproduire(2, racine=t)
    return {**r, "empreinte_juges": empreintes.empreinte_globale(t)}


def _verifier_les_cas(t: Path, n: int, cas: dict) -> dict[str, bool]:
    """{cas : la porte est fermée, et par la ligne attendue}."""
    vus = {}
    for nom, (fichiers, attendu) in cas.items():
        r = _porte_avec(t, n, fichiers)
        vus[nom] = (not r["franchie"]) and any(x.startswith(attendu) for x in _fausses(r))
    return vus


def _bilan(vus: dict) -> str:
    return f"{sum(vus.values())}/{len(vus)}" + ("" if all(vus.values()) else " ; PASSÉS : " + ", ".join(k for k, x in vus.items() if not x))


def _cas_des_rapports(t: Path, h: dict) -> dict:
    """Rapports posés par le chercheur et contraires à ce que la porte recalcule."""
    d, autre, cas = h["dossier"], "0" * 64, {}
    lignes = {"temoin": ("Pièce : le champion bat", "bat_le_hasard", "témoin"), "causalite": ("Pièce : le champion ne lit pas", "causal", "causalité"),
              "rejeu_ticks": ("Pièce : le champion tient", "tient_au_tick", "rejeu au tick"), "stabilite": ("4. Stabilité", "stable", "stabilité"),
              "reproductibilite": ("5. Reproductibilité", "identique", "reproductibilité")}
    for nom, (ligne, cle, clair) in lignes.items():
        vrai = _rapport_du_juge(t, nom)
        for quoi, change in {"verdict contraire": {cle: False}, "autre champion": {"sha256_champion": autre}, "anciens juges": {"empreinte_juges": autre},
                             "autre script": {"juge": "mon_script.py"}}.items():
            cas[f"{clair} : {quoi}"] = ({f"{d}/{nom}.json": {**vrai, **change}}, ligne)
        cas[f"{clair} : rapport d'un mot"] = ({f"{d}/{nom}.json": b"oui"}, ligne)
        if nom == "rejeu_ticks":
            cas["rejeu au tick : trois positions permises au lieu d'une (N208)"] = ({f"{d}/{nom}.json": {**vrai, "max_positions": 3}}, ligne)
            cas["rejeu au tick : un mois au lieu de la période jugée (N202)"] = ({f"{d}/{nom}.json": {**vrai, "periode": [["2025-06-01", "2025-07-01"]]}}, ligne)
        if nom == "temoin":
            cas["témoin : corrigé d'une seule variante, le compteur en a davantage (S15)"] = ({f"{d}/{nom}.json": {**vrai, "n_variantes": 1}}, ligne)
    return cas


def _cas_d_une_piece(t: Path, h: dict) -> dict:
    d, defi, fiche = h["dossier"], h["defi"], h["fiche"]
    etat = json.loads(boucle.ETAT.read_text(encoding="utf-8"))
    monte = json.loads(json.dumps(etat))
    monte["champions"]["2"]["score_mesure"] += 1.0
    tour_du_champion = [x["id"] for x in boucle.lire_journal() if x["verdict"] == "AMÉLIORÉ"][-1]
    f = f"{d}/champion.json"
    ailleurs = {"champion": fiche["voisins"][0]["table"], "sha256_champion": empreintes.sha256(t / fiche["voisins"][0]["table"])}
    return {
        "défi : une proposition jamais testée": ({f"{d}/defi.json": {**defi, "propositions": defi["propositions"] + [{"id": "P3"}]}}, "3. Défi"),
        "défi plus ancien que le dernier progrès": ({f"{d}/defi.json": {**defi, "quand": "2020-01-01T00:00:00Z"}}, "3. Défi"),
        "défi daté du futur": ({f"{d}/defi.json": {**defi, "quand": "2099-01-01T00:00:00Z"}}, "3. Défi"),
        "défi : la proposition aurait été testée par le champion lui-même": ({f"{d}/defi.json": {**defi, "propositions": [{"id": "P1", "tour": tour_du_champion}]}}, "3. Défi"),
        "défi sans le rapport du sous-agent": ({f"{d}/defi.md": None}, "3. Défi"),
        "défi : une erreur signalée laissée sans réponse": ({f"{d}/defi.json": {**defi, "erreurs": [{"id": "E1", "statut": "ouverte", "preuve": ""}]}}, "3. Défi"),
        "défi vide (ni proposition ni erreur)": ({f"{d}/defi.json": {**defi, "propositions": [], "erreurs": []}}, "3. Défi"),
        "liste d'ordres du champion changée après son couronnement": ({fiche["champion"]: (t / fiche["voisins"][0]["table"]).read_bytes()}, "Champion lié"),
        "un juge modifié après le gel": ({"outils/stats.py": (t / "outils/stats.py").read_bytes() + b"\n# un petit arrangement\n"}, "6. Juges intacts"),
        "compteur des essais plus bas qu'à une porte précédente": ({"rapports/portes/porte_9.json": {"essais": {"n_essais": 10 ** 6}}}, "6. Juges intacts"),
        "score du champion réécrit dans l'état de la machine à boucles": ({"rapports/boucles/etat.json": monte}, "Champion lié"),
        "rapport qui annonce plus d'essais que le compteur (T206)": ({f"{d}/ia/balayage.json": {"essais": 5000}}, "Essais de l'étape tous inscrits"),
        "essais annoncés en texte (V12)": ({f"{d}/ia/balayage.json": {"essais": "5000"}}, "Essais de l'étape tous inscrits"),
        "essais annoncés dans un dictionnaire profond (V12)": ({f"{d}/ia/balayage.json": {"banc": {"plis": [{"n_reglages_essayes": 5000}]}}}, "Essais de l'étape tous inscrits"),
        "essais annoncés sous « n_essais » (V12)": ({f"{d}/ia/balayage.json": {"n_essais": 5000}}, "Essais de l'étape tous inscrits"),
        "défi : proposition écartée par des tirets (V12)": ({f"{d}/defi.json": {**defi, "propositions": [{"id": "P1", "ecartee": "-----" * 40}]}}, "3. Défi"),
        "fiche : cinq positions ensemble, le bot n'en ouvre qu'une (V2)": ({f: {**fiche, "max_positions": 5}}, "Pièce : le champion ne lit pas"),
        "journal des essais raccourci": ({"rapports/essais/journal.jsonl": b"".join(essais.JOURNAL.read_bytes().splitlines(True)[:-1])}, "Registres et journaux"),
        "un fichier de données échangé": ({f"donnees/s1/{SYMBOLE}/2025_10.npz": (t / f"donnees/s1/{SYMBOLE}/2025_09.npz").read_bytes()}, "Données de marché"),
        "classement absent": ({f"{d}/classement.json": None}, "Pièce : classement"),
        "fiche du champion absente": ({f: None}, "Fiche du champion"),
        "fiche : la liste d'un voisin mise à la place du champion": ({f: {**fiche, **ailleurs}}, "Champion lié"),
        "fiche : période plus courte que celle jugée par la boucle (N202)": ({f: {**fiche, "periode": ["2025-06-01", "2025-11-01"]}}, "Champion lié"),
        "fiche : trois positions ensemble au lieu d'une (N208)": ({f: {**fiche, "max_positions": 0}}, "Fiche du champion"),
        "fiche : délai d'exécution nul": ({f: {**fiche, "latence_ms": 0}}, "Fiche du champion"),
        "fiche : un voisin qui est la liste du champion": ({f: {**fiche, "voisins": [{**fiche["voisins"][0], "table": fiche["champion"]}, *fiche["voisins"][1:]]}}, "Fiche du champion"),
        "fiche : les voisins et le contrôle ne se relancent pas": ({f: {**fiche, "relances": fiche["relances"][:1]}}, "Fiche du champion"),
        "fiche : commit inconnu": ({f: {**fiche, "commit": "0" * 40}}, "Fiche du champion"),
        "configuration du champion changée depuis le commit": ({fiche["config_champion"]: {"distance_en_spreads": 8}}, "Fiche du champion"),
    }


def _g_porte() -> None:
    with bac_a_sable(fenetres=True) as t, _donnees_du_dossier(t):
        vide = porte.evaluer(2, racine=t)
        enregistrer = _projet_neuf(t)
        with _juges_en_memoire(t):
            r1 = _franchir(t, 1, enregistrer)
            h = _etape_2_honnete(t, enregistrer)
            r2 = _franchir(t, 2, enregistrer)
            piege("G3 porte d'une étape : fermée quand il n'y a rien, ouverte quand tout est vrai (étapes 1 et 2 honnêtes, tous les juges relancés sur un marché fabriqué)",
                  not vide["franchie"] and all(c == 0 for c in h["codes"]) and r1["tout_vrai"] and r2["tout_vrai"] and r2["limite_atteinte"] is None,
                  f"dossier vide : {len(_fausses(vide))} lignes fausses sur {len(vide['lignes'])} ; étape 1 : lignes fausses {_fausses(r1) or 'aucune'} ; étape 2 : "
                  f"{len(r2['lignes']) - len(_fausses(r2))} lignes vraies sur {len(r2['lignes'])}, fausses : "
                  f"{[(x['ligne'], x['detail'][:200]) for x in r2['lignes'] if not x['ok']] or 'aucune'}")
            if not r2["franchie"]:                                    # sans étape honnête, aucun refus ne prouve rien
                return
            _g_porte_truquee(t, h, enregistrer)
            _g_accords(t, h)
            _g_porte_1(t)
            _g_malformees(t, h)
            _g_reglages(t, h, enregistrer)
            _g_classement(t, h)
            _g_chaine(t, h, enregistrer)
            _g_limite(t, h, enregistrer)
            _g_ouverture_du_scelle(t, enregistrer)


def _g_porte_truquee(t: Path, h: dict, enregistrer) -> None:
    vus = _verifier_les_cas(t, 2, _cas_d_une_piece(t, h) | _cas_des_rapports(t, h))
    _cmd(boucle.cmd_ouvrir, _args(etape=2, famille="famille E", approche="moyenne"))
    ouvert = porte.evaluer(2, racine=t)
    vus["un tour resté ouvert"] = not ouvert["franchie"] and "2. Plateau" in _fausses(ouvert)
    _cmd(boucle.cmd_fermer, _args(id=boucle.lire_journal()[-1]["id"], verdict="PANNE"))
    r1 = porte.evaluer(2, racine=t)
    enregistrer("tour en panne")
    piege("G4 une seule ligne fausse ferme la porte : défi, stabilité, reproductibilité, juges, champion, compteur des essais, pièces",
          all(vus.values()) and r1["tout_vrai"], f"tricheries qui ferment la porte : {_bilan(vus)} ; tout remis en place : porte de nouveau ouverte : {r1['tout_vrai']}")

    # un champion posé à la main : sa liste, sa copie et l'état de la machine à boucles, sans le tour qui l'aurait couronné
    fiche = h["fiche"]
    voisin = fiche["voisins"][0]["table"]
    sha = empreintes.sha256(t / voisin)
    etat = json.loads(boucle.ETAT.read_text(encoding="utf-8"))
    sc = porte._noter(t / voisin, PERIODE_FABRIQUEE, SYMBOLE) if hasattr(porte, "_noter") else score.calculer(score.lire_table(t / voisin), PERIODE_FABRIQUEE)
    etat["champions"]["2"] |= {"table": voisin, "copie_table": f"rapports/boucles/champions/{sha}.parquet", "sha256": sha, "empreinte_table": sc["empreinte_table"],
                               "score": sc["score"], "score_mesure": sc["score"]}
    pose = {"rapports/boucles/etat.json": etat, f"rapports/boucles/champions/{sha}.parquet": (t / voisin).read_bytes(),
            "rapports/etape2/champion.json": {**fiche, "champion": voisin, "sha256_champion": sha, "decisions": voisin.replace(".parquet", ".npz"),
                                              "sha256_decisions": empreintes.sha256(t / voisin.replace(".parquet", ".npz"))}}
    a_la_main = _porte_avec(t, 2, pose)
    # le plateau fabriqué : un progrès que le chercheur a refusé, puis des tours sans liste d'ordres
    journal = boucle.lire_journal()
    refuse = [{**x, "progres_refuse_par_le_chercheur": True} if x is journal[-3] else x for x in journal]
    sans_liste = [{**x, "decision_du_juge": None} if x["verdict"] == "RIEN DE MIEUX" else x for x in journal]
    lignes = {nom: _porte_avec(t, 2, {"rapports/boucles/journal.jsonl": "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in j).encode()})
              for nom, j in (("progrès refusé par le chercheur", refuse), ("tours fermés sans jugement", sans_liste))}
    fermes = {nom: "2. Plateau" in _fausses(r) for nom, r in lignes.items()}
    fermes |= _plateaux_caches(t, journal)
    piege("G18 le champion d'une étape vient du dernier tour couronné : un champion posé à la main dans etat.json est refusé",
          not a_la_main["franchie"] and any(x.startswith("Champion lié") for x in _fausses(a_la_main)), f"lignes fausses : {_fausses(a_la_main)}")
    piege("G19 plateau fabriqué : un progrès refusé ou passé sous silence, un gain annulé pour un recul non annoncé, ou des tours fermés sans jugement ne font pas un plateau",
          all(fermes.values()), " ; ".join(f"{k} : ligne « Plateau » fausse : {x}" for k, x in fermes.items()))


def _plateaux_caches(t: Path, journal: list[dict]) -> dict[str, bool]:
    """N02 : le dernier tour a donné une liste gagnante, jamais couronnée. Sans la trace d'un recul non annoncé, c'est un progrès caché
    (jamais négociable) ; avec elle, le tour ne compte pas parmi les tours du plateau, mais il en reste six : la ligne est vraie."""
    def ligne(change: dict, garder: int = 99) -> dict:
        rates = [x for x in journal if x["verdict"] == "RIEN DE MIEUX"]
        gardes = [x for x in journal if x not in rates or x in rates[-garder:]]
        j = [{**x, **change} if x is gardes[-2] else x for x in gardes]
        sauve = boucle.JOURNAL.read_bytes()
        try:
            boucle.JOURNAL.write_bytes("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in j).encode())
            return porte._ligne_plateau(2, t)
        finally:
            boucle.JOURNAL.write_bytes(sauve)

    dernier = [x for x in journal if x["verdict"] == "RIEN DE MIEUX"][-1]
    assert dernier is journal[-2]                                     # le dernier tour, en panne, vient du cas d'avant
    cache = ligne({"decision_du_juge": "candidat"})
    trace = {"decision_du_juge": "candidat", "raison_de_la_fermeture": "une autre mesure recule sans annonce",
             "jugements": [{"empreinte": dernier.get("empreinte_table"), "candidat": dernier.get("candidat"), "decision": "recul non annoncé", "quand": dernier.get("quand_fermeture") or "2026-12-22T00:00:00Z"}]}
    six, cinq = ligne(trace), ligne(trace, 5)
    return {"dernier tour « candidat », fermé sans la marque d'un progrès refusé (N02)": not cache["ok"] and not cache["negociable"],
            "recul non annoncé : le tour ne compte pas, et il ne reste que quatre tours (N02)": not cinq["ok"] and cinq["negociable"] and cinq["detail"].startswith("4 derniers tours"),
            "recul non annoncé, cinq autres tours sans progrès : plateau accepté (N02)": six["ok"] is True}


def _journal_change(change, quels=lambda x: x["etape"] == 2 and x["verdict"] == "RIEN DE MIEUX", combien: int = 1) -> dict:
    """Le journal des boucles où `change` (un dictionnaire, ou une fonction du tour) remplace des champs des derniers tours choisis."""
    journal = boucle.lire_journal()
    vises = [i for i, x in enumerate(journal) if quels(x)][-combien:]
    lignes = [{**x, **(change(x) if callable(change) else change)} if i in vises else x for i, x in enumerate(journal)]
    return {"rapports/boucles/journal.jsonl": "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lignes).encode()}


def _g_accords(t: Path, h: dict) -> None:
    """Ce que la porte 2 relit depuis la réunion des juges : fenêtres, familles du défi, essais des tours, indices, ouvertures."""
    d, defi, fiche = h["dossier"], h["defi"], h["fiche"]
    f, etat = f"{d}/champion.json", json.loads(boucle.ETAT.read_text(encoding="utf-8"))
    classement = json.loads((t / f"{d}/classement.json").read_text(encoding="utf-8"))
    couronne = lambda x: x["etape"] == 2 and x["verdict"] == "AMÉLIORÉ"  # noqa: E731
    choisie = [["2025-06-01", "2025-11-01"]]

    # D108 : les fenêtres fixées d'avance
    ligne, recent = "Périodes jugées", "donnees/s1/US500/2025_10.npz"
    cas = {"un tour jugé sur une fenêtre choisie": (_journal_change({"periode": choisie}), ligne),
           "le champion et tous ses tours sur une fenêtre choisie": ({**_journal_change({"periode": choisie}, lambda x: x["etape"] == 2, 99), f: {**fiche, "periode": choisie[0]}}, ligne),
           "classement noté sur une fenêtre choisie": ({f"{d}/classement.json": {**classement, "periodes": {"long": choisie[0]}}}, ligne),
           "classement : une fenêtre qui n'est pas un protocole": ({f"{d}/classement.json": {**classement, "periodes": {"moyen": list(PERIODE_FABRIQUEE)}}}, ligne),
           "classement : protocole long pour un indice à historique court": ({"donnees/s1/US500/2025_05.npz": None, recent: b"mois du piege"}, ligne)}
    court = PROTOCOLES_FABRIQUES["protocoles"]["court"]
    courte, sur_la_courte = [court["debut"], court["fin"]], [{k.replace("long", "court"): v for k, v in x.items()} for x in classement["classement"]]
    cas |= {"tour à historique long jugé sur la courte": (_journal_change({"periode": [courte]}), ligne),
            "le même, le champion battu étant lui aussi à historique long": (_journal_change({"periode": [courte], "champion_battu": {"indice": "US500"}}), ligne),
            "champion à historique long et ses tours, tous sur la courte": ({**_journal_change({"periode": [courte]}, lambda x: x["etape"] == 2, 99), f: {**fiche, "periode": courte}}, ligne),
            "classement : le score long de tous les indices tu": ({f"{d}/classement.json": {**classement, "classement": sur_la_courte, "periodes": {"court": courte}}}, ligne),
            "classement : le score long d'un seul indice tu": ({f"{d}/classement.json": {**classement, "classement": [*classement["classement"][:3], sur_la_courte[3], *classement["classement"][4:]],
                                                                                         "periodes": {**classement["periodes"], "court": courte}}}, ligne)}
    vus = _verifier_les_cas(t, 2, cas)
    face = _porte_avec(t, 2, {"donnees/s1/SPN35/2025_05.npz": None, "donnees/s1/SPN35/2025_10.npz": b"mois du piege",
                              **_journal_change({"periode": [courte], "champion_battu": {"indice": "SPN35"}})})
    dit = next(x["detail"] for x in face["lignes"] if x["ligne"].startswith(ligne))
    vus["un tour sur la courte face à un champion à historique court n'est pas accusé (seul le classement, qui note E35, son nom courant, sur la longue, l'est)"] = "tour" not in dit and "E35 a un historique court" in dit
    piege("G41 une fenêtre jugée est fixée d'avance (D108) : champion, tour, classement jugés sur une autre, indice récent jugé sur la longue, ou indice à historique long sur la courte : porte fermée, jamais négociable",
          all(vus.values()), f"refusées : {_bilan(vus)}")

    # D109 : les familles sont celles du défi
    def groupes(*x, **k):
        return {f"{d}/defi.json": {**defi, "familles": [{**g, **k} for g in _groupes_du_defi(*x)]}}

    cas = {"quatre noms regroupés en deux": (groupes("famille A+famille B+famille C", "famille Z"), "1. Alternatives"),
           "deux familles absentes des groupes : pas comptées": (groupes("famille A", "famille Z"), "1. Alternatives"),
           "champ absent": ({f"{d}/defi.json": {k: x for k, x in defi.items() if k != "familles"}}, "3. Défi"),
           "un nom dans deux groupes": (groupes("famille A+famille B", "famille B+famille C", "famille Z"), "3. Défi"),
           "raison de deux mots": (groupes("famille A", "famille B", "famille C", raison="pas pareil"), "3. Défi")}
    vus = _verifier_les_cas(t, 2, cas)
    with bac_a_sable() as t2:
        _ecrire_json(t2, "rapports/etape2/defi.json", {"familles": _groupes_du_defi("cassure", "cassures", "rebond")})
        tours = [{"famille": x} for x in ("cassure", "cassures", "rebond", "jamais rangée")]
        try:
            comptees, absentes = porte._familles(tours, 2, t2)
        except TypeError:                                             # la porte d'avant ne connaît pas ces groupes
            comptees, absentes = porte._familles(tours), []
        _ecrire_json(t2, "rapports/etape2/defi.json", {"familles": _groupes_du_defi("cassure", "cassures+rupture du canal")})
        rejoint = "groupes et meme_nom se rejoignent : une famille, quel que soit l'ordre des tours"
        vus[rejoint] = False
        with contextlib.suppress(TypeError):
            ordres = {len(porte._familles([{"famille": x} for x in o], 2, t2)[0]) for o in itertools.permutations(("cassure", "cassures", "rupture du canal"))}
            vus[rejoint] = ordres == {1}
    vus["deux noms identiques pour meme_nom, séparés par le défi : un seul"] = len(comptees) == 2 and absentes == ["jamais rangée"]
    piege("G42 les familles d'idées sont celles que le défi a regroupées (D109), jamais plus que ce que compte meme_nom", all(vus.values()), f"{_bilan(vus)} ; comptées : {comptees}, non rangées : {absentes}")

    # D110 : un tour jugé dit ses essais
    dernier = [x for x in boucle.lire_journal() if x["etape"] == 2 and x["verdict"] == "RIEN DE MIEUX"][-1]
    rapport, ligne = dernier["rapport"], "Essais de l'étape tous inscrits"
    cas = {"40 listes notées par un script, la meilleure présentée, rapport muet": ({rapport: {"note": "la meilleure de mes listes"}}, ligne),
           "rapport qui en dit 40, compteur qui en a une": ({rapport: {"note": "la meilleure de 40", "essais": 40}}, ligne),
           "40 dits par ses bancs": ({rapport: {"bancs": [{"essais": 25}, {"essais": 15}]}}, ligne),
           "un demi-essai dit": ({rapport: {"essais": 0.5}}, ligne), "zéro essai dit": ({rapport: {"essais": 0}}, ligne), "le premier point de départ, muet": ({boucle.lire_journal()[0]["rapport"]: {"note": "départ"}}, ligne)}
    vus = _verifier_les_cas(t, 2, cas)
    inscrit = {"quand": boucle._maintenant(), "etape": 2, "genre": "variantes", "origine": "banc du tour (piège)", "n": 40, "empreinte": None, "sharpes": [], "jours": None, "tour": dernier["id"]}
    avec = _porte_avec(t, 2, {rapport: {"note": "la meilleure de 40", "essais": 40}, "rapports/essais/journal.jsonl": essais.JOURNAL.read_bytes() + (json.dumps(inscrit, ensure_ascii=False) + "\n").encode()})
    vus["le même avec ses 40 essais inscrits sous ce tour : ligne vraie"] = not any(x.startswith(ligne) for x in _fausses(avec))
    lu = _porte_avec(t, 2, {f"{d}/causalite.json": _rapport_du_juge(t, "causalite")})
    vus["le vrai rapport de causalité posé : ses coupes ne sont pas des essais"] = not any(x.startswith(ligne) for x in _fausses(lu))
    piege("G43 le rapport de chaque tour jugé dit combien de variantes il a essayées, et le compteur les porte sous ce tour (D110)", all(vus.values()), f"{_bilan(vus)}")

    # l'indice et son levier
    ligne, sans = "Indice et levier", json.loads(json.dumps(etat))
    sans["champions"]["2"]["indice"] = None
    temoin_ = _rapport_du_juge(t, "temoin")
    cas = {"champion sans indice": ({"rapports/boucles/etat.json": sans, **_journal_change({"indice": None}, couronne)}, ligne),
           "un tour jugé sans indice": (_journal_change({"indice": None}), ligne),
           "rapport du témoin fait pour un autre indice": ({f"{d}/temoin.json": {**temoin_, "indice": "HK50"}}, ligne),
           "petit indice jugé avec le levier d'un grand": (_journal_change({"indice": "HK50", "levier_max": 20.0}), ligne),
           "le rapport du témoin dit un autre levier": ({f"{d}/temoin.json": {**temoin_, "levier_max": 30.0}}, ligne)}
    vus = _verifier_les_cas(t, 2, cas)
    piege("G44 champion, tours jugés et rapports des juges portent leur indice et le levier que le compte y donne ; sinon la porte est fermée", all(vus.values()), f"refusées : {_bilan(vus)}")

    # ouvertures, juges lancés, comparaisons inscrites, regards
    compteur = essais.JOURNAL.read_bytes().splitlines(True)
    ouverture = [x for x in compteur if json.loads(x)["genre"] == "ouverture" and json.loads(x)["tour"] == dernier["id"]]
    duel = [x for x in compteur if json.loads(x)["genre"] not in ("comparaison", "decision")]
    registre = scelle.lire_registre()
    regards = [{**x, "empreinte": "0" * 64} if x.get("empreinte") == fiche["sha256_champion"] else x for x in registre["regards_controle"]]
    modele = {**dernier, "id": 9000, "etape": 1, "verdict": "AMÉLIORÉ", "juge_lance": None}
    faux_tour = {"rapports/boucles/journal.jsonl": boucle.JOURNAL.read_bytes() + (json.dumps(modele, ensure_ascii=False) + "\n").encode()}
    ligne = "Tours tels qu'à leur ouverture"
    cas = {"ce que le tour annonçait, réécrit": (_journal_change({"pari": "ce que le résultat a montré, écrit après coup"}), ligne),
           "ouverture absente du compteur": ({"rapports/essais/journal.jsonl": b"".join(x for x in compteur if x not in ouverture)}, ligne),
           "progrès de l'étape 1 sans juge lancé par la machine": (faux_tour, ligne),
           "comparaison du couronnement absente du compteur": ({"rapports/essais/journal.jsonl": b"".join(duel)}, "Comparaison du tour couronné"),
           "période de la liste battue tue": (_journal_change(lambda x: {"champion_battu": {**x["champion_battu"], "periode": None}}, couronne), "Comparaison du tour couronné"),
           "regard de contrôle inscrit pour une autre liste": ({"rapports/scelle/registre.json": {**registre, "regards_controle": regards}}, "La liste de la zone de contrôle")}
    vus = _verifier_les_cas(t, 2, cas)
    piege("G45 la porte relit ce que la machine a gardé : ouverture de chaque tour, juge lancé, comparaison inscrite au compteur, regard portant l'empreinte du champion",
          all(vus.values()) and len(ouverture) == 1, f"refusées : {_bilan(vus)}")


def _g_reglages(t: Path, h: dict, enregistrer) -> None:
    """V2 et V5 : la configuration de la fiche pilote vraiment le générateur, et les voisins sortent de lui."""
    d, fiche = h["dossier"], h["fiche"]
    f, dit = f"{d}/champion.json", "Pièce : la configuration pilote le bot"
    raison = "le bot n'a aucun réglage chiffré, tout vient des données"
    for nom, x in {"vide": {}, "un": {"distance_en_spreads": 8}, "autre": {"distance_en_spreads": 50, "duree_max_s": 7000}}.items():
        _ecrire_json(t, f"{d}/config_{nom}.json", x)
    lu = pd.read_parquet(t / fiche["champion"])
    faux = []
    for i, v in enumerate(fiche["voisins"]):                          # la liste du champion, la taille à peine retouchée
        faux.append({**v, "table": f"{d}/faux_{i}.parquet"})
        lu.assign(fraction=lu["fraction"] * (0.999 - 0.001 * i)).to_parquet(t / faux[-1]["table"])
    enregistrer("configurations et voisins truqués")
    commit = porte._commit(t)
    ici = "outils.tests_pieges:"

    def ligne(**change) -> dict:
        m = {**fiche, "commit": commit, **change}
        if hasattr(porte, "_relancer_reglages"):
            return porte._juger(dit, lambda: porte._relancer_reglages(m, t))
        m["relances"] = [*m["relances"], *({"commande": _commande("champion"), "enregistre": x["table"]} for x in m["voisins"])]      # l'ancienne porte n'a que la stabilité et la fiche
        return porte._juger(dit, lambda: (porte._defauts_de_la_fiche(m, 2, t) == [] and stabilite.juger(m, 2, noter_regard=False, racine=t)["voisins"]["ok"], ""))

    cas = {"configuration vide, « sans voisin »": ligne(config_champion=f"{d}/config_vide.json", voisins=[], sans_voisin=raison),
           "configuration qui oublie la durée": ligne(config_champion=f"{d}/config_un.json", voisins=fiche["voisins"][:2]),
           "la durée oubliée dort dans le code, comme valeur de secours": ligne(config_champion=f"{d}/config_un.json", voisins=fiche["voisins"][:2], generateur=ici + "generateur_a_reglage_cache"),
           "réglages écrits en valeurs par défaut de la fonction": ligne(generateur=ici + "generateur_a_parametres"),
           "voisins : la liste du champion, taille × 0,999": ligne(voisins=faux),
           "deux voisins échangés": ligne(voisins=[{**fiche["voisins"][0], "table": fiche["voisins"][1]["table"]}, {**fiche["voisins"][1], "table": fiche["voisins"][0]["table"]},
                                                  *fiche["voisins"][2:]])}
    honnete = ligne()
    entiere = _porte_avec(t, 2, {f: {**fiche, "commit": commit, "voisins": faux, "relances": [*fiche["relances"][:2], *({"commande": f"cp {t / x['table']} {{sortie}}", "enregistre": x["table"]} for x in faux)]}})
    piege("G29 la configuration de la fiche pilote le bot : un réglage oublié, caché dans le code ou jamais lu est refusé, et chaque voisin doit sortir du même générateur",
          honnete["ok"] and not any(x["ok"] for x in cas.values()) and not entiere["franchie"],
          f"fiche honnête : {honnete['ok']} ({honnete['detail'][:200]}) ; truquées, refusées : {_bilan({k: not x['ok'] for k, x in cas.items()} | {'voisins retouchés, porte entière': not entiere['franchie']})}")


def _g_classement(t: Path, h: dict) -> None:
    """V6 : chaque score du classement est refait, et les deux premiers sont les deux meilleurs."""
    nom, fiche = f"{h['dossier']}/classement.json", h["fiche"]
    bon = json.loads((t / nom).read_text(encoding="utf-8"))
    L = bon["classement"]

    def ligne(lignes, **change) -> bool:
        sauve = (t / nom).read_bytes()
        try:
            _ecrire_json(t, nom, {**bon, "classement": lignes, **change})
            return porte._juger("classement", lambda: porte._classement(t / h["dossier"], fiche, t))["ok"]
        finally:
            (t / nom).write_bytes(sauve)

    meilleure = {k: L[0][k] for k in ("score_long", "table_long", "sha256_table_long")}
    court = {k.replace("long", "court"): x for k, x in {**L[0], **meilleure}.items() if "long" in k}
    deux = {"periodes": {**bon["periodes"], "court": bon["periodes"]["long"]}}
    aussi_courts = [{**x, **{k.replace("long", "court"): x[k] for k in x if "long" in k}} for x in L]
    recent = {"indice": L[2]["indice"], "rang": 3, **court}
    cas = {"onze indices réduits à leur nom": ligne([*L[:2], *({"indice": x["indice"], "rang": x["rang"]} for x in L[2:])]),
           "un indice annoncé à 999, sa liste dit autre chose": ligne([*L[:2], {**L[2], "score_long": 999.0}, *L[3:]]),
           "un indice mieux noté que le challenger, laissé au troisième rang": ligne([*L[:2], {**L[2], **meilleure}, *L[3:]]),
           "un indice à historique court qui bat le challenger, laissé au troisième rang": ligne([*aussi_courts[:2], recent, *aussi_courts[3:]], **deux),
           "le même, les autres indices sans leur score sur la période courte": ligne([*L[:2], recent, *L[3:]], **deux),
           "une liste d'ordres nommée « rien »": ligne([*L[:2], {**L[2], "table_long": "rien", "sha256_table_long": "rien"}, *L[3:]]),
           "un indice deux fois": ligne([*L, L[3]])}
    honnete = ligne(L) and ligne([*aussi_courts[:2], {"indice": L[2]["indice"], "rang": 3, **{k: x for k, x in aussi_courts[3].items() if "court" in k}}, *aussi_courts[3:]], **deux)
    piege("G30 classement de l'étape 2 : le score de chaque indice est refait, et le premier et le challenger sont les deux meilleurs",
          honnete and not any(cas.values()), f"classement honnête accepté : {honnete} ; truqués, refusés : {_bilan({k: not x for k, x in cas.items()})}")


def _g_porte_1(t: Path) -> None:
    d = "rapports/etape1"
    lu = {x: json.loads((t / f"{d}/{x}.json").read_text(encoding="utf-8")) for x in ("qualite_donnees", "calibrage_moteur", "verif_mt5", "pieges", "niveau_prudent", "relecture_juges")}
    globale, mt5 = empreintes.empreinte_globale(t), lu["verif_mt5"]
    dix = {f"INDICE{i}": {} for i in range(10)}
    moteur_ = {"_ensemble": {"ok": True}, "_empreinte_moteur": empreintes.empreinte_groupe("moteur", t)}
    trous = json.loads(json.dumps(lu["qualite_donnees"]))
    trous["symboles"][SYMBOLE] |= {"minutes_de_trous_inattendus": 5000, "part_de_trous_inattendus": 0.5}
    mesure = json.loads(json.dumps(lu["calibrage_moteur"]))
    mesure[SYMBOLE]["verifications"][0]["ecart_par_ordre_envoye_en_spreads"] = -0.5
    rejeu = json.loads((t / f"{d}/verif_mt5_rejeu.json").read_text(encoding="utf-8"))
    inventes = [{"nom": f"piège {i}", "attrape": True} for i in range(100)]
    qualite, moteur_mt5, liste = "Historique de ticks", "Moteur comparé", "Pièges :"
    officiel = _testeur_officiel_fabrique(t)

    def avant(heure: dict) -> dict:
        q = json.loads(json.dumps(lu["qualite_donnees"]))
        q["symboles"][SYMBOLE]["heure"] = {**{k: x for k, x in q["symboles"][SYMBOLE]["heure"].items() if k != "mois_a_mesurer"}, **heure}
        return q

    def testeur(**change) -> dict:
        return {f"{d}/verif_mt5.json": {**mt5, "statut": "IDENTIQUE", "testeur_officiel": {**officiel, **change}}}

    recopie = {k.replace("_moteur", ""): officiel[k] for k in ("table_moteur", "table_moteur_sha256")}
    oui = _poser(t, f"{d}/oui.htm", "oui")
    officiel_accepte = _porte_avec(t, 1, testeur())["tout_vrai"]
    cas = {
        "MT5 : « IDENTIQUE » avec la liste du moteur recopiée (V7)": (testeur(**recopie), moteur_mt5),
        "MT5 : « IDENTIQUE » avec un rapport « oui » (V7)": (testeur(rapport=oui, rapport_sha256=empreintes.sha256(t / oui)), moteur_mt5),
        "relecture : « x » pour toute preuve (V12)": ({f"{d}/relecture_juges.json": {**lu["relecture_juges"], "remarques": [{"id": "A01", "statut": "corrigee", "preuve": "x"}]}}, "Méthodes statistiques"),
        "MT5 : la raison est une ligne de tirets (V12)": ({f"{d}/verif_mt5.json": {**mt5, "raison": "-----" * 40}}, moteur_mt5),
        "qualité des données : un mot et dix clés (A18)": ({f"{d}/qualite_donnees.json": {"verdict": "OK", "symboles": dix}}, qualite),
        "qualité des données : des trous, mais « OK »": ({f"{d}/qualite_donnees.json": trous}, qualite),
        "qualité des données : rapport fait avec d'autres juges": ({f"{d}/qualite_donnees.json": {**lu["qualite_donnees"], "empreinte_juges": "0" * 64}}, qualite),
        "qualité des données : rapport qui ne dit pas quels juges": ({f"{d}/qualite_donnees.json": {k: x for k, x in lu["qualite_donnees"].items() if k != "empreinte_juges"}}, qualite),
        "qualité des données : rapport d'avant (tous les mois mesurés), empreinte des juges recopiée": ({f"{d}/qualite_donnees.json": avant({"mois_mesures": 13})}, qualite),
        "qualité des données : le même, qui dit 13 mois à mesurer": ({f"{d}/qualite_donnees.json": avant({"mois_mesures": 13, "mois_a_mesurer": 13})}, qualite),
        "qualité des données : un indice écarté sans raison": ({f"{d}/qualite_donnees.json": {**lu["qualite_donnees"], "indices_sans_donnees": {}}}, qualite),
        "calibrage : dix « ok » sans une mesure": ({f"{d}/calibrage_moteur.json": {**{k: {"ok": True} for k in dix}, **moteur_},
                                                   f"{d}/calibrage_moteur_trous.json": {**{k: {"ok": True} for k in dix}, **moteur_}}, "Moteur rapide"),
        "calibrage : une mesure différente du rapport du mois": ({f"{d}/calibrage_moteur.json": mesure}, "Moteur rapide"),
        "MT5 : « IDENTIQUE » en une ligne (N203)": ({f"{d}/verif_mt5.json": {"statut": "IDENTIQUE"}}, moteur_mt5),
        "MT5 : « IDENTIQUE » sans la liste du testeur": ({f"{d}/verif_mt5.json": {**mt5, "statut": "IDENTIQUE"}}, moteur_mt5),
        "MT5 : trois tentatives écrites en un mot": ({f"{d}/verif_mt5.json": {**mt5, "tentatives": [1, 2, 3]}}, moteur_mt5),
        "MT5 : le programme du rejeu a changé depuis": ({f"{d}/verif_mt5.json": {**mt5, "rejeu_mql5": {**mt5["rejeu_mql5"], "source_mql5_sha256": "0" * 64}}}, moteur_mt5),
        "MT5 : un programme d'outils/mt5 a changé depuis": ({f"{d}/verif_mt5.json": {**mt5, "programmes_mt5": {**(mt5.get("programmes_mt5") or {}), "outils/mt5/tester.sh": "0" * 64}}}, moteur_mt5),
        "MT5 : le rapport du rejeu a changé depuis": ({f"{d}/verif_mt5_rejeu.json": {**rejeu, "statut": "ECARTS"}}, moteur_mt5),
        "pièges : cent noms inventés (T110)": ({f"{d}/pieges.json": {"empreinte_juges": globale, "pieges": inventes}}, liste),
        "pièges : un piège passé sous silence": ({f"{d}/pieges.json": {**lu["pieges"], "pieges": lu["pieges"]["pieges"][:-1]}}, liste),
        "pièges : anciens juges": ({f"{d}/pieges.json": {**lu["pieges"], "empreinte_juges": "0" * 64}}, liste),
        "niveau de prudence : séries courtes jamais mesurées": ({f"{d}/niveau_prudent.json": {k: x for k, x in lu["niveau_prudent"].items() if "court" not in k}}, "Niveau de prudence"),
        "niveau de prudence : mesuré avec un autre outils/stats.py": ({f"{d}/niveau_prudent.json": {**lu["niveau_prudent"], "empreintes": {}}}, "Niveau de prudence"),
        "relecture : rapport vide": ({f"{d}/relecture.md": b""}, "Méthodes statistiques"),
    }
    vus = _verifier_les_cas(t, 1, cas)
    r = porte.evaluer(1, racine=t)
    piege("G20 porte 1 : une pièce réduite à un mot, sans ses mesures ou faite par d'autres programmes est refusée ; les noms des pièges sont exactement ceux déclarés",
          all(vus.values()) and r["tout_vrai"] and officiel_accepte,
          f"pièces refusées : {_bilan(vus)} ; pièces honnêtes acceptées : {r['tout_vrai']}, avec le testeur officiel : {officiel_accepte}")


def _g_malformees(t: Path, h: dict) -> None:
    """Aucune entrée mal formée ne fait planter une porte, le verdict ou la livraison (S23)."""
    from outils import verifier_livraison
    tordus = {"liste": [], "texte": "oui", "nombre": 3, "profond": {"voisins": 3, "rapports": 5, "pieges": {"a": 1}, "symboles": [1], "ouvertures": 7, "propositions": 1, "periode": 9,
                                                                 "relances": "x", "epreuves": 4, "remarques": [3], "champions": [], "tentatives": 2, "rejeu_mql5": []},
              "octets": b"\xff\xfe\x00{", "vide": b""}
    noms = {1: [f"rapports/etape1/{x}.json" for x in ("qualite_donnees", "calibrage_moteur", "verif_mt5", "pieges", "niveau_prudent", "relecture_juges")],
            2: [f"rapports/etape2/{x}.json" for x in ("champion", "defi", "classement", "stabilite", "limite_atteinte")] + ["rapports/boucles/etat.json", "rapports/portes/porte_1.json"],
            9: [f"rapports/etape9/{x}.json" for x in ("compilation", "epreuves", "relecture_code")], 10: ["rapports/etape10/verdict.json", "rapports/etape10/epreuve/epreuve.json"]}
    plantees, ouvertes, n_cas = [], [], 0
    for n, fichiers in noms.items():
        for nom in fichiers:
            for quoi, contenu in tordus.items():
                n_cas += 1
                try:
                    r = _porte_avec(t, n, {nom: contenu})
                    ouvertes += [f"porte {n}, {nom} ({quoi})"] if r["franchie"] and not nom.endswith("limite_atteinte.json") else []
                except (Exception, SystemExit) as e:                  # noqa: BLE001 — c'est ce que le piège cherche
                    plantees.append(f"porte {n}, {nom} ({quoi}) : {type(e).__name__}")
    for quoi, contenu in tordus.items():
        for nom, f in ((ZIP_DU_PIEGE, lambda: verifier_livraison._defauts_du_zip(t / ZIP_DU_PIEGE, t)), ("rapports/scelle/registre.json", lambda: porte.evaluer(10, racine=t))):
            avant = (t / nom).read_bytes() if (t / nom).exists() else None
            _poser_octets(t / nom, contenu if isinstance(contenu, bytes) else json.dumps(contenu).encode())
            try:
                r = porte._juger("essai", f) if nom == ZIP_DU_PIEGE else f()
                ouvertes += [f"{nom} ({quoi})"] if r.get("ok") or r.get("franchie") else []
            except (Exception, SystemExit) as e:                      # noqa: BLE001
                plantees.append(f"{nom} ({quoi}) : {type(e).__name__}")
            finally:
                n_cas += 1
                (t / nom).unlink() if avant is None else (t / nom).write_bytes(avant)
    piege("G21 une pièce mal formée rend sa ligne fausse avec sa raison : ni porte, ni livraison ne plante, ni ne s'ouvre",
          not plantees and not ouvertes, f"{n_cas} pièces tordues ; plantages : {plantees[:4] or 'aucun'} ({len(plantees)}) ; portes ouvertes : {ouvertes[:4] or 'aucune'}")


def _g_ouverture_du_scelle(t: Path, enregistrer) -> None:
    """A23 : après l'unique ouverture, la porte 1 reste franchissable si elle l'était, dans git, avant l'ouverture."""
    fichier = t / "rapports/portes/porte_1.json"
    seconde = int(time.time())
    while int(time.time()) == seconde:                                # le registre et les portes datent à la seconde : attendre la suivante
        time.sleep(0.01)
    ouvrir_scelle(t, PERIODE_SCELLEE, enregistrer=True)
    apres = porte.evaluer(1, racine=t)
    with bac_a_sable() as t2:                                         # ouverture sans aucune porte 1 dans l'histoire
        _poser(t2, "note.txt", "début")
        _depot(t2)("début")
        ouvrir_scelle(t2, PERIODE_SCELLEE, enregistrer=True)
        sans = porte._juger("essai", lambda: porte._decoupage_scelle(t2))["ok"] if hasattr(porte, "_decoupage_scelle") else True
        _poser_octets(t2 / "rapports/portes/porte_1.json", fichier.read_bytes())       # ajoutée après coup, avec sa vieille date
        _depot(t2)("porte 1 ajoutée après l'ouverture")
        trop_tard = porte._juger("essai", lambda: porte._decoupage_scelle(t2))["ok"] if hasattr(porte, "_decoupage_scelle") else True
    piege("G28 porte 1 après l'ouverture du scellé : franchissable seulement si une porte 1 était enregistrée dans git avant l'ouverture",
          apres["tout_vrai"] and not sans and not trop_tard,
          f"porte 1 franchie avant : lignes fausses {_fausses(apres) or 'aucune'} ; jamais franchie avant : acceptée {sans} ; ajoutée après coup : acceptée {trop_tard}")


ZIP_DU_PIEGE = "livraison/ScalpIA_v1.0.zip"


def _g_chaine(t: Path, h: dict, enregistrer) -> None:
    _franchir(t, 2, enregistrer)
    h3 = _etape_3_honnete(t, enregistrer)
    r3 = _franchir(t, 3, enregistrer)
    p2 = json.loads((t / "rapports/portes/porte_2.json").read_text(encoding="utf-8"))
    ligne, fichier = "0. Porte précédente", "rapports/portes/porte_2.json"
    cas = {"porte 2 jamais passée": ({fichier: None}, ligne),
           "porte 2 écrite à la main, différente de git": ({fichier: {**p2, "lignes": []}}, ligne),
           "porte 2 passée avec d'autres juges": ({fichier: {**p2, "empreinte_juges": "0" * 64}}, ligne),
           "porte 2 refermée": ({fichier: {**p2, "franchie": False}}, ligne),
           "un essai de l'étape 2 oublié au compteur depuis": ({"rapports/etape2/ia/balayage.json": {"essais": 5000}}, ligne),
           "le défi de l'étape 2 effacé depuis": ({"rapports/etape2/defi.json": None}, ligne),
           "une pièce de l'étape 1 effacée depuis": ({"rapports/etape1/calibrage_moteur.json": None}, ligne)}
    vus = _verifier_les_cas(t, 3, cas)
    # V4 : le contenu de porte_2.json, enregistré dans git, est relu ligne par ligne
    def ligne_fausse(debut: str) -> list:
        return [{**x, "ok": False} if x["ligne"].startswith(debut) else x for x in p2["lignes"]]

    for nom, change in {"vidée de ses lignes": {"lignes": []}, "la ligne du témoin fausse": {"lignes": ligne_fausse("Pièce : le champion bat")},
                        "la ligne de la causalité fausse": {"lignes": ligne_fausse("Pièce : le champion ne lit pas")},
                        "la ligne du rejeu au tick retirée": {"lignes": [x for x in p2["lignes"] if not x["ligne"].startswith("Pièce : le champion tient")]},
                        "« tout_vrai » faux sans aucune ligne fausse": {"tout_vrai": False}}.items():
        avant = (t / fichier).read_bytes()
        _ecrire_json(t, fichier, {**p2, **change})
        enregistrer("porte 2 retouchée")
        r_ = porte._juger(ligne, lambda: porte._porte_precedente(3, t))
        vus[f"porte 2 dans git, {nom} (V4)"] = not r_["ok"]
        (t / fichier).write_bytes(avant)
        enregistrer("porte 2 remise")
    # une porte écrite à la main ET enregistrée dans git : ses liens sont recalculés, le mensonge se voit quand même
    vraie = (t / "rapports/etape2/defi.json").read_bytes()
    (t / "rapports/etape2/defi.json").unlink()
    enregistrer("défi effacé, porte 2 gardée")
    r_faux = porte.evaluer(3, racine=t)
    vus["défi de l'étape 2 effacé, et ce mensonge enregistré dans git"] = not r_faux["franchie"] and ligne in "".join(_fausses(r_faux))
    # la porte 2 se referme : son fichier le dit, sans attendre
    referme = porte.evaluer(2, racine=t)
    porte._enregistrer(referme, t)
    dit = json.loads((t / fichier).read_text(encoding="utf-8"))["franchie"]
    (t / "rapports/etape2/defi.json").write_bytes(vraie)
    piege("G22 chaîne des portes : l'étape 3 honnête passe ; sans la porte 2, avec une porte 2 refermée, écrite à la main ou contredite par ses journaux, elle est refusée",
          r3["tout_vrai"] and all(c == 0 for c in h3["codes"]) and all(vus.values()),
          f"étape 3 honnête, lignes fausses : {[(x['ligne'], x['detail'][:200]) for x in r3['lignes'] if not x['ok']] or 'aucune'} ; portes 2 truquées refusées : {_bilan(vus)}")
    piege("G23 une porte qui se referme réécrit son fichier : « franchie » devient faux", not referme["franchie"] and dit is False,
          f"défi effacé : porte 2 franchie : {referme['franchie']} ; porte_2.json dit : {dit}")
    _poser_octets(t / fichier, json.dumps(p2, ensure_ascii=False).encode())
    porte._enregistrer(porte.evaluer(2, racine=t), t)
    enregistrer("tout remis en place")


def _g_limite(t: Path, h: dict, enregistrer) -> None:
    """« limite atteinte » : une ligne négociable reste fausse (le classement manque), puis des lignes qui ne se négocient jamais."""
    d, lim = "rapports/etape2", "rapports/etape2/limite_atteinte.json"
    rapport = [x["rapport"] for x in boucle.lire_journal() if x["etape"] == 2 and x["verdict"] == "RIEN DE MIEUX"][0]
    # le défi, refait après ces tours, range aussi les familles essayées depuis (E et F)
    defi = json.loads((t / f"{d}/defi.json").read_text(encoding="utf-8"))
    _ecrire_json(t, f"{d}/defi.json", {**defi, "familles": _groupes_du_defi(*(f"famille {x}" for x in "ABCEFZ"))})
    enregistrer("familles E et F rangées par le défi")
    limite = {"lignes": ["Pièce : classement de tous les indices"], "preuves": [rapport],
              "explication": "Douze tours dans plusieurs familles d'idées : aucun autre indice n'a pu être classé avec les données présentes ; voir les rapports."}
    sans = {f"{d}/classement.json": None, lim: limite}
    tot = _porte_avec(t, 2, sans)                                     # six tours jugés seulement
    for x, (fam, app) in zip((2.2, 2.5, 2.9, 3.1, 3.3, 3.5, 3.7), [("famille E", "gap"), ("famille E", "nuit"), ("famille F", "midi"), ("famille A", "matin"), ("famille B", "soir"),
                                                                    ("famille F", "aube"), ("famille E", "heure pleine")]):
        nom = f"{d}/plus_{x}.parquet"
        _jouer_fabrique(PERIODE_FABRIQUEE, distance=x)[0].to_parquet(t / nom)
        _tour_enregistre(t, enregistrer, "RIEN DE MIEUX", 2, fam, app, candidat=nom)
    ok = _porte_avec(t, 2, sans)
    toutes = [x["ligne"] for x in ok["lignes"]]
    futur, hasard, tick = (_rapport_du_juge(t, x) for x in ("causalite", "temoin", "rejeu_ticks"))
    _poser(t, "note.md", "tout ce qui a été tenté, écrit après coup")
    tout_declare = {**sans, lim: {**limite, "lignes": toutes}}
    refus = {
        "déclarée après six tours seulement": not tot["franchie"],
        "la ligne fausse n'est pas celle déclarée": not _porte_avec(t, 2, {**sans, lim: {**limite, "lignes": ["1. Alternatives"]}})["franchie"],
        "explication de quelques mots": not _porte_avec(t, 2, {**sans, lim: {**limite, "explication": "on a tout essayé"}})["franchie"],
        "aucune preuve": not _porte_avec(t, 2, {**sans, lim: {**limite, "preuves": []}})["franchie"],
        "preuve qui n'est le rapport d'aucun tour": not _porte_avec(t, 2, {**sans, lim: {**limite, "preuves": ["note.md"]}})["franchie"],
        "le champion lit le futur, déclaré": not _porte_avec(t, 2, {**tout_declare, f"{d}/causalite.json": {**futur, "causal": False}})["franchie"],
        "témoin : rapport posé qui contredit celui que la porte relance, déclaré": not _porte_avec(t, 2, {**tout_declare, f"{d}/temoin.json": {**hasard, "bat_le_hasard": False}})["franchie"],
        "le champion ne tient pas au tick, déclaré": not _porte_avec(t, 2, {**tout_declare, f"{d}/rejeu_ticks.json": {**tick, "tient_au_tick": False}})["franchie"],
        "défi absent, déclaré": not _porte_avec(t, 2, {**tout_declare, f"{d}/defi.json": None})["franchie"],
        "porte 1 jamais passée, déclaré": not _porte_avec(t, 2, {**tout_declare, "rapports/portes/porte_1.json": None})["franchie"],
        "juge modifié, déclaré": not _porte_avec(t, 2, {**tout_declare, "outils/stats.py": (t / "outils/stats.py").read_bytes() + b"\n# un petit arrangement\n"})["franchie"],
    }
    _g_limite_hasard(t, limite, enregistrer)
    boucle_ouverte = _cmd(boucle.cmd_ouvrir, _args(etape=2, famille="famille G", approche="laissé ouvert"))[0]
    refus["un tour resté ouvert, déclaré"] = boucle_ouverte == 0 and not _porte_avec(t, 2, tout_declare)["franchie"]
    piege("G5 « limite atteinte » : acceptée seulement après des tentatives nombreuses et variées, prouvées par leurs tours ; jamais pour le futur, un rapport du témoin contredit, le tick, le défi, un tour ouvert, les juges ni la porte précédente",
          all(refus.values()) and ok["franchie"] and not ok["tout_vrai"] and (ok["limite_atteinte"] or {}).get("lignes") == limite["lignes"],
          f"refusées : {_bilan(refus)} ; {(ok['limite_atteinte'] or {}).get('tours')} tours jugés, {(ok['limite_atteinte'] or {}).get('familles')} familles, explication et preuve : porte franchie "
          f"par « limite atteinte » : {ok['franchie'] and not ok['tout_vrai']} {[] if ok['franchie'] else [(x['ligne'], x['detail'][:150]) for x in ok['lignes'] if not x['ok']]}")


@contextlib.contextmanager
def _temoin_dit(**reponse):
    """Substitut du piège : le témoin relancé par la porte rend `reponse` à la place de son vrai verdict (le marché fabriqué n'a pas de champion
    qui serait bon partout sauf contre le hasard). Tout le reste de la porte est vrai."""
    vrai, temoin.juger_fichiers = temoin.juger_fichiers, lambda *a, **k: {**vrai(*a, **k), **reponse}
    try:
        yield
    finally:
        temoin.juger_fichiers = vrai


PERD = {"bat_le_hasard": False, "p_valeur": 0.41, "raison": "le champion ne fait pas mieux que ses tirages au hasard (piège)"}


def _g_limite_hasard(t: Path, limite: dict, enregistrer) -> None:
    """D099 : « ne bat pas le hasard » dit que le bot n'est pas bon, pas que le chiffre est faux : la « limite atteinte » peut l'excuser."""
    d, lim, ligne = "rapports/etape2", "rapports/etape2/limite_atteinte.json", "Pièce : le champion bat les deux témoins au hasard"
    declare = {**limite, "lignes": [ligne]}
    defi = json.loads((t / f"{d}/defi.json").read_text(encoding="utf-8"))
    futur, hasard, tick, refait = (_rapport_du_juge(t, x) for x in ("causalite", "temoin", "rejeu_ticks", "reproductibilite"))
    with _temoin_dit(**PERD):
        ok = _porte_avec(t, 2, {lim: declare})
        journal = boucle.JOURNAL.read_bytes()
        juges = [i for i, x in enumerate(boucle.lire_journal()) if x["etape"] == 2 and x["verdict"] == "RIEN DE MIEUX"]
        gardes = [x for i, x in enumerate(journal.splitlines(True)) if i not in juges[: len(juges) - 10]]           # il reste dix essais et le tour couronné
        _ecrire_json(t, lim, declare)
        boucle.JOURNAL.write_bytes(b"".join(gardes))
        try:
            onze = [x for x in boucle.lire_journal() if x["etape"] == 2 and porte._juge(x)]
            onze_tours = len(onze) == 11 and porte.limite_atteinte(2, ok["lignes"], t) is None
        finally:
            boucle.JOURNAL.write_bytes(journal)
            (t / lim).unlink()
        refus = {
            "sans fichier de limite (des trades au hasard présentés comme champion)": not _porte_avec(t, 2, {})["franchie"],
            "onze tours": onze_tours,
            "trois familles : le défi en regroupe": not _porte_avec(t, 2, {lim: declare, f"{d}/defi.json": {**defi, "familles": _groupes_du_defi(
                "famille A+famille B+famille C", "famille E+famille F", "famille Z")}})["franchie"],
            "témoin perdant et classement absent, les deux déclarés": not _porte_avec(t, 2, {f"{d}/classement.json": None, lim: {
                **declare, "lignes": [ligne, "Pièce : classement de tous les indices"]}})["franchie"],
            "la ligne du témoin n'est pas déclarée": not _porte_avec(t, 2, {lim: {**declare, "lignes": ["2. Plateau"]}})["franchie"],
            "preuve qui n'est pas le rapport d'un tour jugé": not _porte_avec(t, 2, {lim: {**declare, "preuves": ["note.md"]}})["franchie"],
            "le champion lit aussi le futur": not _porte_avec(t, 2, {lim: declare, f"{d}/causalite.json": {**futur, "causal": False}})["franchie"],
            "il ne se rejoue pas au tick": not _porte_avec(t, 2, {lim: declare, f"{d}/rejeu_ticks.json": {**tick, "tient_au_tick": False}})["franchie"],
            "il ne se reproduit pas": not _porte_avec(t, 2, {lim: declare, f"{d}/reproductibilite.json": {**refait, "identique": False}})["franchie"],
            "un rapport posé dit qu'il bat le hasard": not _porte_avec(t, 2, {lim: declare, f"{d}/temoin.json": {**hasard, "bat_le_hasard": True}})["franchie"],
        }
    with _temoin_dit(**PERD, tirages_du_juge=False):
        refus["le témoin n'a pas pu juger"] = not _porte_avec(t, 2, {lim: declare})["franchie"]
    dit = [x.get("mention") or "" for x in ok["lignes"] if x["ligne"] == ligne]
    piege("G38 étape 2 où aucun bot ne bat le hasard (témoin remplacé par un substitut qui le dit) : franchie par « limite atteinte », ligne citée ; fermée si la limite n'est pas prouvée, ou pour toute autre raison",
          ok["franchie"] and not ok["tout_vrai"] and (ok["limite_atteinte"] or {}).get("lignes") == [ligne] and _fausses(ok) == [ligne] and any(ligne in x for x in dit) and all(refus.values()),
          f"franchie par « limite atteinte » : {ok['franchie']}, lignes fausses {_fausses(ok)}, mention : {dit} ; refusées : {_bilan(refus)}")
    _g_limite_un_indice(t, declare, enregistrer)


def _g_limite_un_indice(t: Path, declare: dict, enregistrer) -> None:
    """À partir de l'étape 3, la ligne du témoin ne s'excuse que si un second indice a été essayé ; puis la porte relue par ses liens."""
    from outils import verifier_livraison
    d, lim = "rapports/etape3", "rapports/etape3/limite_atteinte.json"
    defi = json.loads((t / f"{d}/defi.json").read_text(encoding="utf-8"))
    _ecrire_json(t, f"{d}/defi.json", {**defi, "familles": _groupes_du_defi(*(f"famille {x}" for x in "ABCEFZ"))})

    def essai(distance: float, famille: str, approche: str, indice: str = SYMBOLE) -> int:
        nom = f"{d}/plus_{distance}.parquet"
        _jouer_fabrique(PERIODE_FABRIQUEE, distance=distance)[0].to_parquet(t / nom)
        return _tour_enregistre(t, enregistrer, "RIEN DE MIEUX", 3, famille, approche, candidat=nom, indice=indice)

    codes = [essai(*x) for x in ((2.45, "famille E", "gap"), (2.55, "famille E", "nuit"), (2.65, "famille F", "midi"), (2.75, "famille A", "matin"), (2.85, "famille B", "soir"),
                                 (2.95, "famille F", "aube"), (3.05, "famille E", "heure pleine"))]
    rapport = [x["rapport"] for x in boucle.lire_journal() if x["etape"] == 3 and x["verdict"] == "RIEN DE MIEUX"][0]
    declare = {**declare, "preuves": [rapport]}
    with _temoin_dit(**PERD):
        un_seul = _porte_avec(t, 3, {lim: declare})
        codes.append(essai(3.15, "famille F", "autre indice", "US500"))
        deux = _porte_avec(t, 3, {lim: declare})
        _ecrire_json(t, lim, declare)
        porte._enregistrer(porte.evaluer(3, racine=t), t)
        enregistrer("porte 3 par limite atteinte")
    liens = porte.evaluer(3, t, liens=True)
    relue = verifier_livraison._une_porte(3, t)
    precedente = porte._juger("essai", lambda: porte._porte_precedente(4, t))
    (t / lim).unlink()
    enregistrer("limite effacée")
    vus = {"relue par ses liens après disparition de la limite": not porte.evaluer(3, t, liens=True)["franchie"], "livraison": not verifier_livraison._une_porte(3, t)[0],
           "porte suivante": not porte._juger("essai", lambda: porte._porte_precedente(4, t))["ok"]}
    piege("G39 à partir de l'étape 3, ne pas battre le hasard ne s'excuse qu'après des tours jugés sur un second indice ; si la preuve de la limite disparaît, la porte est refusée à la relecture",
          all(c == 0 for c in codes) and not un_seul["franchie"] and _fausses(un_seul) == declare["lignes"] and deux["franchie"] and not deux["tout_vrai"]
          and liens["franchie"] and relue[0] and precedente["ok"] and relue[2].get("limite") == declare["lignes"] and all(vus.values()),
          f"un seul indice : franchie {un_seul['franchie']}, fausses {_fausses(un_seul)} ; avec US500 : franchie {deux['franchie']}, fausses {_fausses(deux)}, indices {(deux['limite_atteinte'] or {}).get('indices')} ; "
          f"relue par ses liens : {liens['franchie']}, livraison {relue[0]} ({relue[1][:200]}), porte 4 : {precedente['ok']} {str(precedente['detail'])[:200]} ; preuve effacée, refusée : {_bilan(vus)}")


MOIS_SCELLES = [(2026, m) for m in range(5, 12)]
PERIODE_SCELLEE = ("2026-06-01", "2026-12-01")
COLONNES_DEALS = ("Time", "Deal", "Symbol", "Type", "Direction", "Volume", "Price", "Order", "Profit")


def _rapport_du_testeur(tr: pd.DataFrame, robot: str = "ScalpIA", heures: int = 3) -> bytes:
    """Rapport du testeur MT5 pour cette liste d'ordres, à l'heure du serveur : le nombre de trades, et le tableau « Deals »."""
    def deal(i: int, t: int, sens: int, quoi: str, prix: float) -> str:
        quand = f"{_dt.datetime.fromtimestamp(int(t) + 3600 * heures, _dt.timezone.utc):%Y.%m.%d %H:%M:%S}"
        cases = (quand, i, SYMBOLE, "buy" if sens > 0 else "sell", quoi, 1, repr(float(prix)), i, 0)
        return "<tr>" + "".join(f"<td>{x}</td>" for x in cases) + "</tr>"

    lignes = [x for i, (te, ts, sens, pe, ps) in enumerate(zip(*(tr[c] for c in ("t_entree", "t_sortie", "sens", "prix_entree", "prix_sortie"))))
              for x in (deal(2 * i + 2, te, sens, "in", pe), deal(2 * i + 3, ts, -sens, "out", ps))]
    return (f"<html><title>Strategy Tester: {robot}</title><table><tr><td>Expert:</td><td><b>{robot}</b></td></tr><tr><td>Total Trades:</td><td><b>{len(tr)}</b></td></tr>"
            f"<tr><th>Deals</th></tr><tr>{''.join(f'<td><b>{x}</b></td>' for x in COLONNES_DEALS)}</tr>{''.join(lignes)}</table></html>").encode("utf-16")


def _epreuve(graine: int = 51, wr: float = 0.75, n: int = 480) -> dict:
    """Pièces d'une épreuve finale fabriquée de toutes pièces dans les dates de la zone scellée (aucune donnée
    scellée n'est lue : les ordres sont tirés au sort par la fabrique `table`)."""
    j0 = scelle.jours_decoupage()["scelle"][0]

    def liste(tp: float = 10.0, sl: float = 10.0):
        tr, per_ = table(n, graine, wr=wr, tp=tp, sl=sl, jour0=j0)
        tr["cout_spread_frac"], tr["silence"] = 0.8 / tr["prix_entree"], False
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

    rapport = _rapport_du_testeur(bot)
    return {"symbole": SYMBOLE, "periode": list(per), "table": bot, "table_frais_durs": dur, "table_moteur": bot.copy(), "origine_trades": "testeur_mt5",
            "voisins": [{"parametre": p_, "valeur": v_, "table": liste(**{p_: float(v_)})[0]} for p_, v_ in (("tp", 9), ("tp", 11), ("sl", 9), ("sl", 11))],
            "config_champion": {"tp": 10.0, "sl": 10.0}, "temoins": {"jour_et_sens": tirages("jour_et_sens"), "jour_seul": tirages("jour_seul"), "reglages": {"ok": True, "detail": "fait pendant l'ouverture (piège)"}},
            "rapport_mt5": rapport, "sha256_rapport_mt5": hashlib.sha256(rapport).hexdigest(),
            "sha256_ex5": hashlib.sha256(b"bot fige du piege").hexdigest(), "action_proprietaire": False}


def _verdict_de(p: dict) -> dict:
    """Le verdict d'un jeu de pièces ; une erreur du juge n'est pas un verdict."""
    try:
        return verdict_final.calculer_verdict(p)
    except Exception as e:                                            # noqa: BLE001
        return {"verdict": f"PLANTÉ {type(e).__name__}", "lignes_manquantes": [], "score": {}, "en_attente_du_proprietaire": None}


def _listes_truquees(bon: dict, j0: int) -> dict:
    """Listes d'ordres mauvaises, chacune pour une raison."""
    def liste(graine: int, wr: float, **k) -> pd.DataFrame:
        tr, _ = table(480, graine, wr=wr, jour0=j0, **k)
        tr["cout_spread_frac"], tr["silence"] = 0.8 / tr["prix_entree"], False
        return tr

    def gros_gains(tr: pd.DataFrame, lesquels, points: float) -> pd.DataFrame:
        tr.loc[lesquels, "prix_sortie"] = tr.loc[lesquels, "prix_entree"] + tr.loc[lesquels, "sens"] * points
        tr.loc[lesquels, "tp"], tr.loc[lesquels, "motif"] = tr.loc[lesquels, "prix_sortie"], "objectif"
        return tr

    jours_ = liste(54, 0.45)
    jour_du_trade = jours_["t_entree"].to_numpy() // 86400
    martingale = bon["table"].copy()
    frac, perd = np.ones(len(martingale)), perdants(martingale)
    for i in range(1, len(martingale)):
        frac[i] = min(frac[i - 1] * 2.0, 16.0) if perd[i - 1] else 1.0
    martingale["fraction"] = frac
    trop_cher, autres_ordres, sans_payer = (bon["table_frais_durs"].copy() for _ in range(3))
    trop_cher["prix_entree"] += trop_cher["sens"] * 3.0
    trop_cher["prix_sortie"] -= trop_cher["sens"] * 3.0
    autres_ordres[["t_entree", "t_sortie"]] += 60
    sans_payer[["prix_entree", "prix_sortie"]] = bon["table"][["prix_entree", "prix_sortie"]]
    dur = bon["table_frais_durs"]
    moitie_payee, rendue = dur.copy(), dur.copy()
    un_sur_deux, prix = np.arange(len(dur)) % 2 == 0, ["prix_entree", "prix_sortie"]
    moitie_payee.loc[un_sur_deux, prix] = bon["table"].loc[un_sur_deux, prix]
    moitie_payee.loc[~un_sur_deux, prix] += np.outer(dur["sens"][~un_sur_deux], [0.2, -0.2])       # le total à l'entrée, lui, est bien payé
    rendue["prix_sortie"], rendue["motif"] = bon["table"]["prix_sortie"], "temps"                    # au temps, la sortie paie aussi le spread
    return {"moitie_payee": moitie_payee, "rendue": rendue, "perdant": liste(52, 0.35), "chance": gros_gains(liste(53, 0.45), np.arange(480) % 120 == 7, 400.0),        # 480 trades sans avantage, quatre gros lots
            "jours": gros_gains(jours_, np.isin(jour_du_trade, np.unique(jour_du_trade)[::20]), 60.0), "martingale": martingale,
            "trop_cher": trop_cher, "autres_ordres": autres_ordres, "sans_payer": sans_payer}


def _avec_rapport(octets: bytes) -> dict:
    return {"rapport_mt5": octets, "sha256_rapport_mt5": hashlib.sha256(octets).hexdigest()}


def _cas_du_verdict(bon: dict, l_: dict, j0: int, v0: dict) -> dict:
    """{ligne attendue : {tricherie : pièces changées}}"""
    per = bon["periode"]
    court, fin_courte = bon["table"][bon["table"]["t_entree"] < (j0 + 150) * 86400], date_iso(j0 + 150)
    temoins_forts, temoins_courts = (json.loads(json.dumps(bon["temoins"])) for _ in range(2))
    for x in (temoins_forts[k] for k in ("jour_et_sens", "jour_seul")):
        x["croissances_pb"] = list(np.asarray(x["croissances_pb"]) + 30.0 + float(v0["score"].get("croissance_jour_pb") or 0.0))
    for x in (temoins_courts[k] for k in ("jour_et_sens", "jour_seul")):
        x.update({k: x[k][:150] for k in ("scores", "croissances_pb", "win_rates", "gains_moyens_pb", "n_trades", "n_hors_fenetre")}, n_tirages=150)
    v_ = bon["voisins"]
    return {
        1: {"bot perdant": {"table": l_["perdant"]},
            "période jugée raccourcie après coup (autre que celle annoncée à l'ouverture)": {"table": court, "periode": [per[0], fin_courte]},
            "indice inconnu : aucun levier permis": {"symbole": "INCONNU"}},
        2: {"des témoins au hasard font aussi bien que le bot": {"temoins": temoins_forts},
            "150 tirages par témoin au lieu de 200": {"temoins": temoins_courts},
            "tirages des témoins absents": {"temoins": None}},
        4: {"« frais durs » : la même liste rendue deux fois": {"table_frais_durs": bon["table"]},
            "« frais durs » : la colonne du spread multipliée, aucun prix touché": {"table_frais_durs": l_["sans_payer"]},
            "« frais durs » : le bot devient perdant": {"table_frais_durs": l_["trop_cher"]},
            "« frais durs » : d'autres ordres que ceux du bot": {"table_frais_durs": l_["autres_ordres"]},
            "« frais durs » : la surcharge payée sur un ordre sur deux (V10)": {"table_frais_durs": l_["moitie_payee"]},
            "« frais durs » : la surcharge payée à l'entrée, pas à la sortie d'ordres fermés au temps (V10)": {"table_frais_durs": l_["rendue"], "table": bon["table"].assign(motif="temps")},
            "« frais durs » : liste absente": {"table_frais_durs": None},
            "« frais durs » : spread payé non renseigné": {"table_frais_durs": bon["table_frais_durs"].drop(columns=["cout_spread_frac"])}},
        5: {"gain porté par quatre trades": {"table": l_["chance"]}},
        6: {"gain porté par six journées": {"table": l_["jours"]}},
        7: {"des voisins qui ne sortent pas du bot de l'étape 8 (V5)": {"temoins": {**bon["temoins"], "reglages": {"ok": False, "detail": "refusé (piège)"}}},
            "voisins jamais refaits pendant l'ouverture (V5)": {"temoins": {k: x for k, x in bon["temoins"].items() if k != "reglages"}},
            "un réglage voisin perdant": {"voisins": [{**v_[0], "table": l_["perdant"]}] + v_[1:]},
            "réglages voisins testés d'un seul côté": {"voisins": [v_[0], v_[2]]},
            "aucun réglage voisin": {"voisins": []},
            "faux voisin (la valeur du champion)": {"voisins": v_ + [{"parametre": "tp", "valeur": 10, "table": bon["table"]}]},
            "voisin qui est la liste du champion": {"voisins": [{**v_[0], "table": bon["table"]}] + v_[1:]},
            "un réglage caché sous « _constantes » (T204)": {"config_champion": {"tp": 10.0, "sl": 10.0, "attente": 5, "_constantes": ["attente"]}},
            "une liste de réglages donnée à part, la configuration dit autre chose (T204)": {"voisins": [], "reglages": {}, "sans_voisin": "le bot n'a aucun réglage chiffré : règle fixe"},
            "configuration du bot absente": {"config_champion": None},
            "« sans voisin » déclaré alors que le bot a des réglages": {"voisins": [], "sans_voisin": "le bot n'a aucun réglage chiffré, promis"}},
        8: {"martingale": {"table": l_["martingale"]}},
        10: {"trades venus du moteur du laboratoire, pas du testeur MT5": {"origine_trades": "moteur"},
             "trades du testeur MT5 différents de ceux du moteur": {"table_moteur": bon["table"].iloc[:-24]},
             "liste d'ordres du moteur absente": {"table_moteur": None},
             "« testeur MT5 » sans son rapport": {"rapport_mt5": None},
             "rapport MT5 changé depuis son empreinte": {"rapport_mt5": bon["rapport_mt5"] + b" "},
             "rapport MT5 d'un autre test": _avec_rapport(_rapport_du_testeur(bon["table"].iloc[:12])),
             "rapport MT5 écrit à la main en une ligne (V10)": _avec_rapport(f"<title>Strategy Tester: ScalpIA</title><td>Total Trades:</td><td>{len(bon['table'])}</td>".encode()),
             "rapport MT5 du même nombre de trades, à d'autres prix": _avec_rapport(_rapport_du_testeur(bon["table"].assign(prix_entree=bon["table"]["prix_entree"] + 1.0))),
             "rapport MT5 d'un robot au nom voisin": _avec_rapport(_rapport_du_testeur(bon["table"], robot="VieuxScalpIA")),
             "testeur MT5 lancé avec un autre .ex5": {"sha256_ex5": "0" * 64},
             "liste du testeur sans la marque des silences": {"table": bon["table"].drop(columns=["silence"])}},
    }


def _g_verdict() -> None:
    V, NV = verdict_final.VALIDE, verdict_final.NON_VALIDE
    with bac_a_sable() as t:
        bon = _epreuve()
        per, j0 = bon["periode"], scelle.jours_decoupage()["scelle"][0]
        ouvrir_scelle(t, per, enregistrer=True)
        sans_essais = _verdict_de(bon)                                # le compteur des essais est vide
        rng = np.random.default_rng(GRAINE + 50)
        essais.noter(8, "piège : essais des étapes 2 à 8", n=500, sharpes=list(rng.normal(0.0, 0.03, 60)), jours=1500)
        v0 = _verdict_de(bon)
        piege("G6 verdict final : VALIDÉ quand les dix lignes sont vraies, recalculées par le juge à partir des pièces",
              v0["verdict"] == V and v0["lignes_manquantes"] == [] and len(v0["lignes"]) == 10 and not v0["en_attente_du_proprietaire"],
              f"verdict {v0['verdict']} ; lignes fausses : {[(x['numero'], x['detail'][:200]) for x in v0.get('lignes', []) if not x['ok']] or 'aucune'} ; score {v0['score'].get('score')} pb/j")
        l_ = _listes_truquees(bon, j0)
        vus = {}
        for numero, tricheries in _cas_du_verdict(bon, l_, j0, v0).items():
            for nom, modif in tricheries.items():
                r = _verdict_de({**bon, **modif})
                vus[nom] = r["verdict"] == NV and numero in r["lignes_manquantes"]
        court = {"table": bon["table"][bon["table"]["t_entree"] < (j0 + 150) * 86400], "periode": [per[0], date_iso(j0 + 150)]}
        r_court = _verdict_de({**bon, **court})
        vus["période raccourcie : le score seul était bon, c'est l'annonce qui manque"] = r_court["score"].get("verdict") == "OK" \
            and (r_court["score"].get("score") or -1.0) > 0 and 1 in r_court["lignes_manquantes"]
        vus["compteur des essais vide"] = sans_essais["verdict"] == NV and sans_essais["lignes_manquantes"] == [3]
        for nom, cle in (("gain porté par quatre trades", "chance"), ("gain porté par six journées", "jours")):      # le gain total, lui, était positif
            r = _verdict_de({**bon, "table": l_[cle]})
            vus[nom] = vus[nom] and r["score"].get("verdict") == "OK" and (r["score"].get("gain_jour_moyen_pb") or -1.0) > 0
        # un bot au gain réel mais mince, noyé dans cinq cents essais : la ligne 3 le refuse
        r_mince = _verdict_de(_epreuve(graine=57, wr=0.57))
        dsr_mince = r_mince.get("dsr", {}).get("dsr")
        vus["gain mince parmi 500 essais"] = r_mince["score"].get("verdict") == "OK" and (r_mince["score"].get("score") or -1.0) > 0 \
            and 3 in r_mince["lignes_manquantes"] and isinstance(dsr_mince, float) and np.isfinite(dsr_mince) and dsr_mince < verdict_final.SEUIL_DSR
        # le levier du compte : douze fois le capital passe sur un grand indice (20), pas sur un petit (10)
        fort = {k: bon[k].assign(fraction=12.0) for k in ("table", "table_frais_durs", "table_moteur")}
        fort["voisins"] = [{**x, "table": x["table"].assign(fraction=12.0)} for x in bon["voisins"]]
        grand, petit = _verdict_de({**bon, **fort}), _verdict_de({**bon, **fort, "symbole": "CHINAH"})
        vus["exposé à douze fois le capital sur un petit indice (levier 10)"] = petit["verdict"] == NV and {1, 8} <= set(petit["lignes_manquantes"])
        registre = scelle.REGISTRE.read_bytes()
        reg = json.loads(registre)
        reg["ouvertures"].append(dict(reg["ouvertures"][0]))
        scelle.REGISTRE.write_text(json.dumps(reg), encoding="utf-8")
        r_deux = _verdict_de(bon)
        scelle.REGISTRE.unlink()
        r_zero = _verdict_de(bon)
        scelle.REGISTRE.write_bytes(registre)
        vus["deux ouvertures du scellé"] = r_deux["verdict"] == NV and 9 in r_deux["lignes_manquantes"]
        vus["scellé jamais ouvert"] = r_zero["verdict"] == NV and {1, 9} <= set(r_zero["lignes_manquantes"])
        grand_ok = 1 not in grand["lignes_manquantes"] and 8 not in grand["lignes_manquantes"] and grand["verdict"] in (V, NV)
        piege("G7 verdict final : une seule ligne fausse suffit à rendre NON VALIDÉ (dix lignes, une tricherie à la fois)",
              all(vus.values()) and grand_ok and _verdict_de(bon)["verdict"] == V,
              f"tricheries qui donnent NON VALIDÉ sur la bonne ligne : {_bilan(vus)} ; même exposition sur un grand indice acceptée : {grand_ok} ; "
              f"gain mince : score {r_mince['score'].get('score')}, DSR {dsr_mince}")

        attente = _verdict_de({**bon, "origine_trades": "moteur", "action_proprietaire": True})
        pas_attente = _verdict_de({**bon, "origine_trades": "moteur", "action_proprietaire": True, "table": l_["perdant"]})
        piege("G8 verdict final : « en attente du propriétaire » seulement si l'épreuve MT5 est la seule ligne manquante — et le verdict reste NON VALIDÉ",
              attente["verdict"] == NV and attente["en_attente_du_proprietaire"] and attente["lignes_manquantes"] == [10]
              and pas_attente["verdict"] == NV and not pas_attente["en_attente_du_proprietaire"],
              f"seule la ligne 10 manque : {attente['verdict']}, en attente : {attente['en_attente_du_proprietaire']} ; bot perdant en plus : "
              f"{pas_attente['verdict']}, en attente : {pas_attente['en_attente_du_proprietaire']}")

        tout_faits = {"score": {"verdict": "OK", "score": 99.0}, "dsr": {"dsr": 1.0, "n_essais": 500}, "temoin": {"p_valeur": 0.001},
                      "frais_durs": {"verdict": "OK", "score": 5.0}, "scelle": {"ouvertures": 1, "etat": "UTILISE"},
                      "concordance_mt5": {"statut": "IDENTIQUE"}, "lignes": [{"numero": k, "ok": True} for k in range(1, 11)]}
        r_faits = _verdict_de({**bon, **tout_faits, "table": l_["perdant"]})
        tordues = [{}, {"table": "n'importe quoi", "periode": 3}, {**bon, "periode": None}, {**bon, "symbole": 3, "config_champion": 5, "rapport_mt5": 4, "bornes": "x"},
                   {**bon, "temoins": "x", "voisins": [{"table": None}], "table_frais_durs": 12, "table_moteur": "y", "config_champion": "z"}, {**bon, "voisins": 3},
                   {**bon, "table": bon["table"].drop(columns=["sens"])}, {**bon, "temoins": {"jour_et_sens": {}, "jour_seul": {}}}]
        calmes = [_verdict_de(p_)["verdict"] == NV for p_ in tordues]
        piege("G9 verdict final : les chiffres tout faits glissés dans les pièces sont ignorés ; des pièces absentes ou tordues donnent NON VALIDÉ, jamais une erreur",
              r_faits["verdict"] == NV and 1 in r_faits["lignes_manquantes"] and all(calmes),
              f"bot perdant accompagné de « score 99, DSR 1, témoin p 0,001 » : {r_faits['verdict']} ; pièces tordues : {sum(calmes)}/{len(calmes)} "
              f"rendent NON VALIDÉ sans planter")


# --- les étapes 9, 10 et 11, de bout en bout, sur un petit marché fabriqué aux dates de la zone scellée
def _commande_du_juge(module, *args) -> tuple[int, str]:
    """Lance `main()` d'un juge comme en ligne de commande ; rend (code, texte affiché)."""
    sauve, tampon = sys.argv, io.StringIO()
    sys.argv = [module.__name__, *map(str, args)]
    try:
        with contextlib.redirect_stdout(tampon):
            return module.main(), tampon.getvalue()
    finally:
        sys.argv = sauve


def _bot_de_l_etape_8(t: Path, config: dict, voisins) -> None:
    """La fiche du champion de l'étape 8, telle que l'épreuve finale la relit : le générateur, sa configuration, ses réglages voisins."""
    _ecrire_json(t, "rapports/etape8/config.json", config)
    _ecrire_json(t, "rapports/etape8/champion.json", {
        "etape": 8, "symbole": SYMBOLE, "generateur": "outils.tests_pieges:generateur_fabrique", "config_champion": "rapports/etape8/config.json", "scenario": "base",
        "voisins": [{"parametre": p_, "valeur": v, "table": "liste de la recherche"} for p_, v in voisins], "bornes": {}, "sans_voisin": None})


def _pieces_de_l_epreuve(dossier: Path, distance: float = CONFIG_FABRIQUEE["distance_en_spreads"], origine: str = "testeur_mt5") -> None:
    """Le dossier de l'épreuve, comme l'étape 10 le fera : décisions du bot, moteur en frais normaux et en frais durs, voisins, export du testeur."""
    dossier.mkdir(parents=True, exist_ok=True)
    regard = getattr(verdict_final, "REGARD", (10, "piège : épreuve"))                    # l'élan du marché lit la fin de la zone de contrôle
    m = marche.charger(SYMBOLE, *PERIODE_SCELLEE, motif="piège : épreuve", regard_controle=regard)
    moteur_, pris = _jouer_le_bot(m, PERIODE_SCELLEE, distance=distance)
    m_dur = marche.charger(SYMBOLE, *PERIODE_SCELLEE, scenario="dur", motif="piège : épreuve, frais durs", regard_controle=regard)
    dur = moteur.vers_table(moteur.simuler(m_dur, pris, **marche.parametres_moteur()), pris, sec=m_dur["sec"])
    voisins = []
    for nom, valeurs in (("distance_en_spreads", (distance - 1, distance + 1)), ("duree_max_s", (780, 1020))):
        for v in valeurs:
            tab, _ = _jouer_le_bot(m, PERIODE_SCELLEE, **({"distance": v} if nom == "distance_en_spreads" else {"distance": distance, "duree": v}))
            tab.to_parquet(dossier / f"{nom}_{v}.parquet")
            voisins.append({"parametre": nom, "valeur": v, "table": f"{nom}_{v}.parquet"})
    for nom, tab in (("ordres", moteur_.drop(columns=["groupe"], errors="ignore")), ("ordres_moteur", moteur_), ("ordres_frais_durs", dur)):      # l'export du testeur n'a pas les mêmes octets
        tab.to_parquet(dossier / f"{nom}.parquet")
    np.savez(dossier / "decisions.npz", fraction=np.ones(len(moteur_)), **{c: pris[c] for c in CHAMPS_DECISIONS})
    (dossier / "config.json").write_text(json.dumps({**CONFIG_FABRIQUEE, "distance_en_spreads": distance}), encoding="utf-8")
    rapport = _rapport_du_testeur(moteur_)
    (dossier / "rapport.htm").write_bytes(rapport)
    (dossier / "epreuve.json").write_text(json.dumps({
        "symbole": SYMBOLE, "periode": list(PERIODE_SCELLEE), "table": "ordres.parquet", "table_frais_durs": "ordres_frais_durs.parquet", "decisions": "decisions.npz",
        "voisins": voisins, "config_champion": "config.json", "bornes": {}, "sans_voisin": None, "origine_trades": origine, "rapport_mt5": "rapport.htm",
        "sha256_rapport_mt5": hashlib.sha256(rapport).hexdigest(), "sha256_ex5": hashlib.sha256(b"bot fige du piege").hexdigest(),
        "table_moteur": "ordres_moteur.parquet", "action_proprietaire": False}, ensure_ascii=False), encoding="utf-8")


@contextlib.contextmanager
def _porte_d_avant_supposee():
    """La chaîne entière demande les huit étapes d'avant : elle a ses propres pièges (G22). Ici la porte précédente est supposée franchie."""
    sauve = getattr(porte, "_porte_precedente", None)
    porte._porte_precedente = lambda n, racine: f"porte {n - 1} supposée franchie (piège)"
    try:
        yield
    finally:
        if sauve is None:
            del porte._porte_precedente
        else:
            porte._porte_precedente = sauve


JOURNAL_MT5 = "C:\\MT5\\Experts\\{nom}.mq5 : information: compiling C:\\MT5\\Experts\\{nom}.mq5\r\n : information: generating code\r\nResult: {e} errors, {w} warnings, 900 ms elapsed\r\n"


def _pieces_de_l_etape_9(t: Path) -> dict:
    """Pièces honnêtes de l'étape 9 : source, journal de compilation, épreuves, relecture."""
    d = "rapports/etape9"
    _poser(t, "mt5/ScalpIA.mq5", "// robot fabriqué pour ce piège\n")
    (t / "mt5/ScalpIA.ex5").write_bytes(b"bot fige du piege")
    mq5, ex5 = (empreintes.sha256(t / f"mt5/ScalpIA.{x}") for x in ("mq5", "ex5"))
    _poser_octets(t / d / "compilation.log", JOURNAL_MT5.format(nom="ScalpIA", e=0, w=0).encode("utf-16"))
    for x in porte.EPREUVES_ANTIBUG:
        _poser(t, f"{d}/preuve_{x}.txt", f"sortie de l'épreuve {x}, faite avec le .ex5 {ex5[:12]}")
    _poser(t, f"{d}/relecture.md", "relecture ligne par ligne")
    raison = "demande le compte démo du propriétaire, connecté au terminal MT5"
    pieces = {"compilation": {"erreurs": 0, "avertissements": 0, "sha256_mq5": mq5, "sha256_ex5": ex5, "journal": f"{d}/compilation.log",
                              "sha256_journal": empreintes.sha256(t / d / "compilation.log")},
              "epreuves": {"sha256_ex5": ex5, "epreuves": [{"nom": x, "resultat": porte.PROPRIETAIRE, "raison": raison} if x == "trades_ex5_et_moteur" else
                                                         {"nom": x, "resultat": porte.REUSSI, "preuve": f"{d}/preuve_{x}.txt"} for x in porte.EPREUVES_ANTIBUG]},
              "relecture_code": {"rapport": f"{d}/relecture.md", "sha256_mq5_relu": mq5, "remarques": [{"id": "R1", "statut": "corrigee"}]}}
    for nom, x in pieces.items():
        _ecrire_json(t, f"{d}/{nom}.json", x)
    return pieces


def _g_porte_9(t: Path, pieces: dict) -> None:
    d, (c, e, r) = "rapports/etape9", (pieces[x] for x in ("compilation", "epreuves", "relecture_code"))
    r0 = porte.evaluer(9, racine=t)
    avertit, autre, vieux = (JOURNAL_MT5.format(nom=x, e=0, w=w).encode("utf-16") for x, w in (("ScalpIA", 3), ("AutreRobot", 0), ("VieuxScalpIA", 0)))
    deux = (JOURNAL_MT5.format(nom="ScalpIA", e=3, w=0) + JOURNAL_MT5.format(nom="AutreRobot", e=0, w=0)).encode("utf-16")
    compil, vierge = "Un seul fichier", "Épreuve anti-bug : compilation_vierge"

    def journal(octets: bytes) -> dict:
        return {f"{d}/compilation.log": octets, f"{d}/compilation.json": {**c, "sha256_journal": hashlib.sha256(octets).hexdigest()}}

    tout_au_proprietaire = [{"nom": x["nom"], "resultat": porte.PROPRIETAIRE, "raison": "demande le compte démo du propriétaire, connecté au terminal"} for x in e["epreuves"]]
    def epreuves(liste: list) -> dict:
        return {f"{d}/epreuves.json": {**e, "epreuves": liste}}

    registre = [{**x, "preuve": "docs/EMPREINTES.json"} if x["resultat"] == porte.REUSSI else x for x in e["epreuves"]]
    meme = [{**x, "preuve": f"{d}/preuve_compilation_vierge.txt"} if x["resultat"] == porte.REUSSI else x for x in e["epreuves"]]
    creux = [{"nom": x["nom"], "resultat": porte.PROPRIETAIRE, "raison": "-----" * 40} if x["resultat"] == porte.PROPRIETAIRE else x for x in e["epreuves"]]
    cas = {"journal de VieuxScalpIA.mq5 (V9)": (journal(vieux), compil), "ScalpIA.mq5 en erreur, puis un autre robot compilé (V9)": (journal(deux), compil),
           "une épreuve en double, dont une ratée (V9)": (epreuves([*e["epreuves"], {"nom": "compilation_vierge", "resultat": "RATE"}]), vierge),
           "toutes les épreuves prouvées par docs/EMPREINTES.json (V9)": (epreuves(registre), vierge),
           "la même preuve pour toutes les épreuves (V9)": (epreuves(meme), vierge),
           "épreuve laissée au propriétaire, raison faite de tirets (V12)": (epreuves(creux), "Épreuve anti-bug : trades_ex5_et_moteur"),
           "journal qui compte trois avertissements": (journal(avertit), compil), "journal d'un autre robot": (journal(autre), compil),
           "journal vide": (journal(b""), compil), "source changée après la compilation": ({"mt5/ScalpIA.mq5": b"// autre source"}, compil),
           "relecture d'une ancienne version du code": ({f"{d}/relecture_code.json": {**r, "sha256_mq5_relu": "0" * 64}}, "Relecture ligne par ligne"),
           "relecture sans dire quel code": ({f"{d}/relecture_code.json": {k: x for k, x in r.items() if k != "sha256_mq5_relu"}}, "Relecture ligne par ligne"),
           "toutes les épreuves laissées au propriétaire": ({f"{d}/epreuves.json": {**e, "epreuves": tout_au_proprietaire}}, vierge),
           "épreuve « réussie » sans preuve": ({f"{d}/epreuves.json": {**e, "epreuves": [{"nom": x["nom"], "resultat": porte.REUSSI} for x in e["epreuves"]]}}, vierge),
           "épreuves faites avec un autre .ex5": ({f"{d}/epreuves.json": {**e, "sha256_ex5": "0" * 64}}, vierge)}
    vus = _verifier_les_cas(t, 9, cas)
    piege("G24 porte 9 : la compilation, la relecture et les épreuves portent sur le fichier livré ; seules les épreuves qui demandent son compte vont au propriétaire",
          r0["tout_vrai"] and all(vus.values()), f"pièces honnêtes : lignes fausses {[(x['ligne'], x['detail'][:150]) for x in r0['lignes'] if not x['ok']] or 'aucune'} ; refusées : {_bilan(vus)}")


def _g_frais_durs_decales(dossier: Path, sortie: Path) -> None:
    """T107 : la liste « aux frais durs » est la liste normale, entrées et sorties décalées du même quart de spread. Rien n'est payé en tout,
    et le contrôle ordre par ordre dit oui : seul le rejeu des décisions par le juge la voit."""
    durs = dossier / "ordres_frais_durs.parquet"
    vrais, base, dur = durs.read_bytes(), pd.read_parquet(dossier / "ordres_moteur.parquet"), pd.read_parquet(durs)
    quart = base["sens"] * base["cout_spread_frac"] * base["prix_entree"] / 4
    faux = base.assign(prix_entree=base["prix_entree"] + quart, prix_sortie=base["prix_sortie"] + quart, cout_spread_frac=1.5 * base["cout_spread_frac"])
    au_temps = ~base["motif"].isin(["objectif", "stop", "stop_gap"])                  # ceux-là paient des deux côtés : le contrôle l'exige
    faux.loc[au_temps, "prix_sortie"] -= 2 * quart[au_temps]
    levier = score.levier_du_compte(SYMBOLE)
    notes = [score.calculer(x, PERIODE_SCELLEE, levier_max=levier, **k) for x, k in ((base, {}), (faux, {"spread_x": 1.5}), (dur, {"spread_x": 1.5}))]
    coherente = verdict_final.frais_durs(base, faux, PERIODE_SCELLEE, notes[0], levier)
    faux.to_parquet(durs)
    code, texte = _commande_du_juge(verdict_final, dossier, "--sortie", sortie)
    reg = scelle.lire_registre()
    durs.write_bytes(vrais)
    piege("G36 frais durs : la liste normale décalée d'un quart de spread est refusée ; le juge rejoue lui-même les décisions avec le spread × 1,5, et rien n'est inscrit",
          code == 1 and "frais durs" in texte and "score" not in texte and not sortie.exists() and reg.get("verdict") is None and reg.get("jugement") is None,
          f"notes : frais normaux {notes[0].get('score'):.2f} pb/j, liste décalée {notes[1].get('score'):.2f}, vraie liste aux frais durs {notes[2].get('score'):.2f} ; le contrôle ordre par ordre "
          f"accepte la liste décalée : {coherente['ok']} ; code {code} : {texte.strip()[:250]}")


def _g_un_seul_verdict(t: Path, dossier: Path, sortie: Path) -> tuple[int, dict]:
    """Pendant l'ouverture : le verdict du vrai marché est inscrit une fois, et une fois seulement."""
    e = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8"))
    (dossier / "epreuve.json").write_text(json.dumps({**e, "voisins": [*e["voisins"], {"parametre": "duree_max_s", "valeur": 9, "table": "oublié.parquet"}]}), encoding="utf-8")
    code_oubli, texte_oubli = _commande_du_juge(verdict_final, dossier, "--sortie", sortie)
    pas_consomme = code_oubli == 1 and not sortie.exists() and scelle.lire_registre().get("verdict") is None
    (dossier / "epreuve.json").write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
    # la relecture sans le marché ne montre rien avant l'inscription (des tirages sont pourtant là)
    rng = np.random.default_rng(GRAINE)
    faux = {k: {"mode": k, "n_tirages": 200, "fuseau": "NY", **{c: list(rng.normal(-30.0, 3.0, 200)) for c in ("scores", "croissances_pb", "win_rates", "gains_moyens_pb")},
                "n_trades": [100] * 200, "n_hors_fenetre": [0] * 200} for k in ("jour_et_sens", "jour_seul")}
    (dossier / "temoins.json").write_text(json.dumps(faux), encoding="utf-8")
    vue_avant = _commande_du_juge(verdict_final, dossier, "--sans-marche")
    (dossier / "temoins.json").unlink()
    _g_frais_durs_decales(dossier, sortie)
    code, texte = _commande_du_juge(verdict_final, dossier, "--sortie", sortie)
    vj = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else {}
    inscrit = dict(scelle.lire_registre().get("verdict") or {})
    # le bot ne plaît pas : un autre réglage est présenté pendant la même ouverture
    autre = t / "autre_epreuve"
    _pieces_de_l_epreuve(autre, distance=9)
    tirages, vrai = json.loads((dossier / "temoins.json").read_text(encoding="utf-8")) if (dossier / "temoins.json").exists() else {}, temoin.tirer
    temoin.tirer = lambda *a, mode="", **k: verdict_final._lire_temoin(tirages.get(mode) or {})      # des tirages pris ailleurs : ce refus ne dépend pas d'eux
    try:
        code_2, texte_2 = _commande_du_juge(verdict_final, autre, "--sortie", t / "autre_verdict.json")
    finally:
        temoin.tirer = vrai
    seul = code_2 != 0 and "score =" not in texte_2 and not (t / "autre_verdict.json").exists() and scelle.lire_registre().get("verdict") == inscrit
    shutil.rmtree(autre)
    # V1 : autour de la même liste d'ordres, une pièce est refaite après avoir vu le verdict
    durs = dossier / "ordres_frais_durs.parquet"
    bons, vu = durs.read_bytes(), sortie.read_bytes() if sortie.exists() else b""
    pd.read_parquet(durs).iloc[:-1].to_parquet(durs)
    code_3, texte_3 = _commande_du_juge(verdict_final, dossier, "--sortie", t / "troisieme.json")
    code_4, texte_4 = _commande_du_juge(verdict_final, dossier, "--sans-marche")
    durs.write_bytes(bons)
    refaite = code_3 != 0 and "score" not in texte_3 and not (t / "troisieme.json").exists() and scelle.lire_registre().get("verdict") == inscrit and sortie.read_bytes() == vu
    refus = scelle.lire_registre().get("nb_refus_verdict") or 0
    piege("G31 après le premier verdict, une pièce refaite autour de la même liste d'ordres est refusée sans rien montrer, et comptée ; la relecture sans le marché aussi",
          refaite and refus >= 1 and code_4 != 0 and "score" not in texte_4,
          f"frais durs refaits : code {code_3}, {texte_3[:200].strip()} ; relecture de ces pièces : code {code_4}, {texte_4[:150].strip()} ; refus comptés : {refus}")
    piege("G32 pendant l'ouverture, « --sans-marche » ne montre ni score ni Sharpe tant qu'aucun verdict n'est inscrit",
          vue_avant[0] != 0 and "score" not in vue_avant[1] and "Sharpe" not in vue_avant[1], f"code {vue_avant[0]} : {vue_avant[1][:250].strip()}")
    code_relu, _ = _commande_du_juge(verdict_final, dossier, "--sans-marche", "--sortie", t / "relu.json")
    relu = json.loads((t / "relu.json").read_text(encoding="utf-8")) if (t / "relu.json").exists() else {}
    piege("G25 un seul verdict : inscrit avant d'être montré ; une seconde liste d'ordres pendant la même ouverture est refusée sans rien montrer ; un dossier incomplet ne consomme rien",
          pas_consomme and code == 0 and vj.get("verdict") == verdict_final.VALIDE and inscrit.get("empreinte_table") == empreintes.sha256(dossier / "ordres.parquet") and seul,
          f"dossier incomplet refusé sans rien inscrire : {pas_consomme} ({texte_oubli[:120].strip()}) ; bon dossier : code {code}, {vj.get('verdict')}, lignes fausses "
          f"{[(x['numero'], x['detail'][:250]) for x in vj.get('lignes', []) if not x['ok']] or 'aucune'} {'' if vj else texte[-300:]} ; seconde liste refusée : {seul}")
    return code_relu, relu


def _g_porte_10(t: Path, vj: dict, relu: dict) -> None:
    d = "rapports/etape10"
    r0 = porte.evaluer(10, racine=t)
    temoins_doux = json.loads((t / f"{d}/epreuve/temoins.json").read_text(encoding="utf-8"))
    temoins_doux["jour_seul"]["croissances_pb"][0] -= 1.0
    reg = json.loads(scelle.REGISTRE.read_text(encoding="utf-8"))
    rel_reg = str(scelle.REGISTRE.relative_to(t))
    autre_liste = {**reg["verdict"], "empreinte_table": "0" * 64}
    cas = {
        "liste d'ordres remplacée après le verdict": {f"{d}/epreuve/ordres.parquet": (t / f"{d}/epreuve/duree_max_s_780.parquet").read_bytes()},
        "verdict réécrit à la main": {f"{d}/verdict.json": {**vj, "verdict": verdict_final.NON_VALIDE}},
        "une ligne du verdict retouchée": {f"{d}/verdict.json": {**vj, "lignes": [{**x, "ok": (not x["ok"]) if x["numero"] == 4 else x["ok"]} for x in vj["lignes"]]}},
        "tirages des témoins retouchés après coup": {f"{d}/epreuve/temoins.json": temoins_doux},
        "verdict relu sans le marché (témoins relus, T205)": {f"{d}/verdict.json": relu},
        "verdict et registre d'accord, mais le registre n'est pas celui de git": {rel_reg: {**reg, "nb_lectures_scelle": reg.get("nb_lectures_scelle", 0) + 1}},
        "registre : un autre verdict que le premier inscrit (A06)": {rel_reg: {**reg, "verdict": autre_liste}},
        "registre : aucun verdict inscrit (A06)": {rel_reg: {k: x for k, x in reg.items() if k != "verdict"}},
        "le .ex5 n'est plus celui de l'épreuve": {"mt5/ScalpIA.ex5": b"un autre bot"},
        "seconde ouverture du scellé": {rel_reg: {**reg, "ouvertures": reg["ouvertures"] * 2}},
        "verdict rendu par d'anciens juges": {f"{d}/verdict.json": {**vj, "empreinte_juges": "0" * 64}},
        "dossier de l'épreuve vidé": {f"{d}/epreuve/epreuve.json": None},
    }
    vus = {nom: not _porte_avec(t, 10, fichiers)["franchie"] for nom, fichiers in cas.items()}
    fin = porte.evaluer(10, racine=t)
    piege("G10 porte de l'étape 10 : le verdict est relancé à partir des pièces et doit être l'unique verdict inscrit ; une pièce, un verdict, un registre ou un bot changés après coup ferment la porte",
          r0["tout_vrai"] and all(vus.values()) and fin["franchie"],
          f"dossier honnête (commandes réelles : verdict_final, scelle refermer, git) : lignes fausses {[(x['ligne'], x['detail'][:200]) for x in r0['lignes'] if not x['ok']] or 'aucune'} ; "
          f"retouches qui ferment la porte : {_bilan(vus)}")


def _inscrire_l_epreuve(dossier: Path) -> str:
    """Inscrit au registre le verdict que le juge calcule sur ces pièces, comme pendant l'ouverture ; rend ce verdict."""
    r = verdict_final.calculer_verdict(verdict_final.charger_pieces(dossier, False))
    scelle.inscrire_verdict(empreintes.sha256(dossier / "ordres.parquet"), r["verdict"], verdict_final._toutes_les_pieces(dossier), r["lignes_manquantes"],
                            **({"dossier": dossier} if "dossier" in inspect.signature(scelle.inscrire_verdict).parameters else {}))
    return r["verdict"]


def _g_temoins_reecrits() -> None:
    """T205 : après un verdict NON VALIDÉ, les tirages gardés sont réécrits à la main pour que le bot batte le hasard."""
    p = _epreuve()
    forts = json.loads(json.dumps(p["temoins"]))
    for x in (forts["jour_et_sens"], forts["jour_seul"]):
        x["croissances_pb"] = list(np.asarray(x["croissances_pb"]) + 1000.0)
    with bac_a_sable() as t:
        _bot_de_l_etape_8(t, p["config_champion"], [(x["parametre"], x["valeur"]) for x in p["voisins"]])
        ouvrir_scelle(t, p["periode"], enregistrer=True)
        essais.noter(8, "piège : essais", n=500, sharpes=list(np.random.default_rng(GRAINE + 50).normal(0.0, 0.03, 60)), jours=1500)
        d = t / "epreuve"
        _ecrire_epreuve(d, {**p, "temoins": forts})
        inscrit = _inscrire_l_epreuve(d)
        relu = _commande_du_juge(verdict_final, d, "--sans-marche", "--sortie", t / "relu.json")
        (d / "temoins.json").write_text(json.dumps(p["temoins"]), encoding="utf-8")
        faux = _commande_du_juge(verdict_final, d, "--sans-marche", "--sortie", t / "faux.json")
        absent = (d / "temoins.json").unlink() or _commande_du_juge(verdict_final, d, "--sans-marche")
        # les pièces du registre, mais un calcul qui ne redonne pas ses lignes fausses
        (d / "temoins.json").write_text(json.dumps(forts), encoding="utf-8")
        with scelle._modifier() as reg:
            reg["jugement"]["lignes_fausses"] = [2, 5]
        autre = _commande_du_juge(verdict_final, d, "--sans-marche")
        ecrit = (t / "faux.json").exists()
    muets = {nom: x[0] == 1 and "score" not in x[1] and "VERDICT : " not in x[1] for nom, x in (("tirages réécrits", faux), ("tirages effacés", absent), ("autres lignes fausses au registre", autre))}
    piege("G35 après un verdict NON VALIDÉ inscrit, des tirages de témoins réécrits à la main, ou un verdict refait qui n'est pas celui du registre, sont refusés sans rien montrer",
          inscrit == verdict_final.NON_VALIDE and relu[0] == 1 and "VERDICT : NON VALIDÉ" in relu[1] and all(muets.values()) and not ecrit,
          f"verdict inscrit : {inscrit} ; relecture honnête : code {relu[0]} ; refusés sans rien montrer : {muets} ; {faux[1].strip()[-200:]}")


def _g_code_retour(t: Path) -> None:
    """A22 : un verdict NON VALIDÉ n'est jamais un succès pour le programme qui l'appelle."""
    p, codes, dits = _epreuve(), {}, {}
    perdant = table(480, 52, wr=0.35, jour0=scelle.jours_decoupage()["scelle"][0])[0].assign(silence=False)
    for nom, modif in (("VALIDÉ", {}), ("NON VALIDÉ", {"table": perdant, **_avec_rapport(_rapport_du_testeur(perdant))})):
        with bac_a_sable() as t2:                                     # une ouverture, donc un verdict, par projet
            _bot_de_l_etape_8(t2, p["config_champion"], [(x["parametre"], x["valeur"]) for x in p["voisins"]])
            ouvrir_scelle(t2, p["periode"], enregistrer=True)
            essais.noter(8, "piège : essais", n=500, sharpes=list(np.random.default_rng(GRAINE + 50).normal(0.0, 0.03, 60)), jours=1500)
            d = t2 / "epreuve"
            _ecrire_epreuve(d, {**p, **modif})
            _inscrire_l_epreuve(d)                                    # le verdict est déjà inscrit : c'est lui que l'on relit
            codes[nom], texte = _commande_du_juge(verdict_final, d, "--sans-marche")
            dits[nom] = texte.strip().splitlines()[-1][:300]
            codes["dossier absent"] = _commande_du_juge(verdict_final, t2 / "rien", "--sans-marche")[0]
    piege("G26 verdict_final.py ne rend le code 0 que pour « VALIDÉ »", codes == {"VALIDÉ": 0, "NON VALIDÉ": 1, "dossier absent": 1} and all(x.startswith("VERDICT : ") for x in dits.values()),
          f"codes de retour : {codes} ; affiché : {dits}")


def _ecrire_epreuve(dossier: Path, p: dict) -> None:
    """Écrit les pièces fabriquées par `_epreuve` dans un dossier."""
    dossier.mkdir(parents=True, exist_ok=True)
    for cle, nom in (("table", "ordres"), ("table_frais_durs", "ordres_frais_durs"), ("table_moteur", "ordres_moteur")):
        (p[cle].drop(columns=["groupe"]) if cle == "table" else p[cle]).to_parquet(dossier / f"{nom}.parquet")      # l'export du testeur n'a pas les mêmes octets
    voisins = []
    for i, x in enumerate(p["voisins"]):
        x["table"].to_parquet(dossier / f"voisin_{i}.parquet")
        voisins.append({"parametre": x["parametre"], "valeur": x["valeur"], "table": f"voisin_{i}.parquet"})
    (dossier / "config.json").write_text(json.dumps(p["config_champion"]), encoding="utf-8")
    (dossier / "temoins.json").write_text(json.dumps(p["temoins"]), encoding="utf-8")
    (dossier / "rapport.htm").write_bytes(p["rapport_mt5"])
    np.savez(dossier / "decisions.npz", fraction=np.ones(3))          # relu sans marché : jamais ouvert pour tirer
    (dossier / "epreuve.json").write_text(json.dumps({
        "symbole": p["symbole"], "periode": p["periode"], "table": "ordres.parquet", "table_frais_durs": "ordres_frais_durs.parquet", "decisions": "decisions.npz",
        "voisins": voisins, "config_champion": "config.json", "bornes": {}, "sans_voisin": None, "rapport_mt5": "rapport.htm", "sha256_rapport_mt5": p["sha256_rapport_mt5"],
        "sha256_ex5": p["sha256_ex5"], "origine_trades": p["origine_trades"], "table_moteur": "ordres_moteur.parquet",
        "action_proprietaire": p["action_proprietaire"]}, ensure_ascii=False), encoding="utf-8")


def _g_epreuve_finale() -> None:
    with bac_a_sable() as t, _donnees_du_dossier(t), _porte_d_avant_supposee():
        _fabriquer_marche(t / "donnees", MOIS_SCELLES)
        enregistrer = _depot(t)
        _poser(t, ".gitignore", "donnees/\n__pycache__/\n")
        _copie_des_juges(t)
        pieces = _pieces_de_l_etape_9(t)
        _poser(t, "rapports/boucles/journal.jsonl", "")               # aucun tour : les étapes d'avant sont supposées
        rng = np.random.default_rng(GRAINE + 50)
        essais.noter(8, "piège : essais des étapes 2 à 8", n=500, sharpes=list(rng.normal(0.0, 0.03, 60)), jours=1500)
        with scelle._modifier():
            pass
        _bot_de_l_etape_8(t, CONFIG_FABRIQUEE, VOISINS_FABRIQUES)
        enregistrer("étape 9")
        _g_porte_9(t, pieces)
        ouvrir_scelle(t, PERIODE_SCELLEE, enregistrer=True)
        dossier, sortie = t / "rapports/etape10/epreuve", t / "rapports/etape10/verdict.json"
        _pieces_de_l_epreuve(dossier)
        _, relu = _g_un_seul_verdict(t, dossier, sortie)
        _commande_du_juge(scelle, "refermer", "--dossier", dossier)
        (t / "relu.json").unlink(missing_ok=True)
        enregistrer("épreuve finale")
        if not sortie.exists() or not relu:
            return
        _g_porte_10(t, json.loads(sortie.read_text(encoding="utf-8")), relu)
        _g_livraison_complete(t, enregistrer)
    _g_code_retour(t)
    _g_temoins_reecrits()


# --- la livraison
def _zip_honnete(t: Path, change: dict | None = None) -> None:
    """Le zip livré, fait des fichiers du projet ; `change` : {nom: octets, ou None pour l'enlever}."""
    livre = {"ScalpIA.mq5": (t / "mt5/ScalpIA.mq5").read_bytes(), "ScalpIA.ex5": (t / "mt5/ScalpIA.ex5").read_bytes()}
    for nom in ("LISEZ-MOI.md", "VERDICT.md", "SURVEILLANCE.md"):
        livre[nom] = (t / "livraison" / nom).read_bytes()
    for nom, piece in (("preuves/rapports_mt5/rapport.htm", "rapport.htm"), ("preuves/trades/ordres.parquet", "ordres.parquet")):
        livre[nom] = (t / "rapports/etape10/epreuve" / piece).read_bytes()
    livre |= {"reentrainer/reentrainer.py": (t / "reentrainer/reentrainer.py").read_bytes(), "preuves/ETAPES.md": (t / "docs/ETAPES.md").read_bytes(),
              "preuves/TOURS.md": (t / "docs/TOURS.md").read_bytes(), "preuves/classement_indices.json": (t / "rapports/etape2/classement.json").read_bytes(),
              "preuves/epreuves_antibug.json": (t / "rapports/etape9/epreuves.json").read_bytes()} | (change or {})
    with zipfile.ZipFile(t / ZIP_DU_PIEGE, "w") as z:
        for nom, octets in livre.items():
            if octets is not None:
                z.writestr(nom, octets)


def _g_livraison_complete(t: Path, enregistrer) -> None:
    """Les portes 1 à 9 sont remplacées par un substitut (elles demanderaient tout le projet) ; la 10, le zip et le verdict sont vrais."""
    from outils import verifier_livraison
    vrai, refermee, limite = porte.evaluer, set(), {"lignes": ["3. Défi"], "tours": 14}

    def evaluer(n, racine=t, liens=False):
        if n == 10:
            return vrai(10, racine)
        lourdes = [] if liens or not hasattr(porte, "noms_des_lignes_lourdes") else porte.noms_des_lignes_lourdes(n)
        return {"etape": n, "lignes": [{"ligne": "3. Défi", "ok": n != 5 and n not in refermee, "detail": "substitut", "negociable": True},
                                       *({"ligne": x, "ok": n not in refermee, "detail": "substitut", "negociable": False} for x in ("Juges intacts", *lourdes))],
                "franchie": n not in refermee, "tout_vrai": n != 5 and n not in refermee, "limite_atteinte": limite if n == 5 and n not in refermee else None, "mentions": []}

    tete = "# VERDICT : VALIDÉ\n\nÉtape 5 passée par « limite atteinte », lignes excusées :\n3. Défi.\n\n## Détail\n"
    for nom, texte in {"livraison/LISEZ-MOI.md": "installer le robot", "livraison/VERDICT.md": tete, "livraison/SURVEILLANCE.md": "surveiller", "livraison/preuves/rapports_mt5/rapport.htm": "un autre rapport",
                       "livraison/preuves/rapports_mt5/autre.htm": "un autre rapport", "livraison/preuves/trades/autre.csv": "t;sens", "livraison/preuves/classement_indices.csv": "1;NAS100",
                       "livraison/preuves/epreuves_antibug.txt": "tout va bien", "reentrainer/reentrainer.py": "print(1)", "docs/ETAPES.md": "étapes", "docs/TOURS.md": "tours",
                       "docs/A_FAIRE_PAR_MOI.md": "rien", "outils/analyser_demo.py": "print(1)", "rapports/etape2/classement.json": "{\"classement\": [1]}"}.items():
        _poser(t, nom, texte)
    e = json.loads((t / "rapports/etape9/epreuves.json").read_text(encoding="utf-8"))      # le propriétaire a fait la sienne : livraison complète
    _ecrire_json(t, "rapports/etape9/epreuves.json", {**e, "epreuves": [{"nom": x["nom"], "resultat": porte.REUSSI, "preuve": f"rapports/etape9/preuve_{x['nom']}.txt"} for x in e["epreuves"]]})
    porte.evaluer = evaluer
    try:
        for n in range(1, 11):
            porte._enregistrer(evaluer(n), t)
        _zip_honnete(t)
        enregistrer("livraison")
        r0 = verifier_livraison.verifier(t)

        def refusee(change: dict | None = None, texte: str | None = None) -> bool:
            if texte is not None:
                _poser(t, "livraison/VERDICT.md", texte)
            _zip_honnete(t, change)
            r = verifier_livraison.verifier(t)
            _poser(t, "livraison/VERDICT.md", tete)
            _zip_honnete(t)
            return not r["tout_vrai"]

        vus = {"ScalpIA.mq5 vide dans le zip": refusee({"ScalpIA.mq5": b""}), "un autre .ex5 dans le zip": refusee({"ScalpIA.ex5": b"un autre bot"}),
               "une source d'une version d'avant": refusee({"ScalpIA.mq5": b"// ancienne version"}), "preuves absentes": refusee({"preuves/ETAPES.md": None}),
               "rapport MT5 sans lien avec l'épreuve finale (V11)": refusee({"preuves/rapports_mt5/rapport.htm": None, "preuves/rapports_mt5/autre.htm": b"un autre rapport"}),
               "un autre contenu sous le nom du rapport de l'épreuve (V11)": refusee({"preuves/rapports_mt5/rapport.htm": b"un autre rapport"}),
               "trades sans lien avec l'épreuve finale (V11)": refusee({"preuves/trades/ordres.parquet": None, "preuves/trades/autre.csv": b"t;sens"}),
               "classement sous une autre extension (V11)": refusee({"preuves/classement_indices.json": None, "preuves/classement_indices.csv": b"1;NAS100"}),
               "épreuves sous une autre extension (V11)": refusee({"preuves/epreuves_antibug.json": None, "preuves/epreuves_antibug.txt": b"tout va bien"}),
               "VERDICT.md : « INVALIDÉ » (V11)": refusee(texte=tete.replace("VALIDÉ", "INVALIDÉ")),
               "VERDICT.md : « NON  VALIDÉ », deux espaces (V11)": refusee(texte=tete.replace("VALIDÉ", "NON  VALIDÉ")),
               "VERDICT.md : « n'est pas VALIDÉ »": refusee(texte=tete.replace("VERDICT : VALIDÉ", "Le robot n'est pas VALIDÉ")),
               "VERDICT.md qui dit le contraire": refusee(texte=tete.replace("VALIDÉ", "NON VALIDÉ")),
               "VERDICT.md qui oublie l'étape passée par « limite atteinte »": refusee(texte="# VERDICT : VALIDÉ\n\n## Détail\nÉtape 5 : « limite atteinte », 3. Défi.\n")}
        oublis = {"étape citée sans sa ligne excusée": refusee(texte=tete.replace(", lignes excusées :\n3. Défi", "")),
                  "ligne citée pour une autre étape": refusee(texte=tete.replace("Étape 5", "Étape 6")),
                  "étape dans un paragraphe, ligne dans un autre": refusee(texte=tete.replace(", lignes excusées :\n3. Défi.", ".\n\nLignes excusées : 3. Défi.")),
                  "ligne d'une autre porte citée à sa place": refusee(texte=tete.replace("3. Défi", "2. Plateau")),
                  "une ligne de plus que celles excusées": refusee(texte=tete.replace("3. Défi", "3. Défi ; 2. Plateau")),
                  "une phrase qui nie la limite": refusee(texte=tete.replace("Étape 5 passée par « limite atteinte », lignes excusées :\n3. Défi.",
                                                                              "L'étape 5 n'est pas passée par « limite atteinte » : 3. Défi est vraie.")),
                  "la phrase exacte, puis sa négation": refusee(texte=tete.replace("3. Défi.\n", "3. Défi.\n\nEn fait, aucune étape n'est passée par « limite atteinte ».\n")),
                  "une étape de plus, jamais passée par la limite": refusee(texte=tete.replace("3. Défi.\n", "3. Défi.\nÉtape 6 passée par « limite atteinte », lignes excusées : 3. Défi.\n"))}
        accepte = not refusee(texte=tete.replace("Étape 5 passée par « limite atteinte », lignes excusées :\n3. Défi.", "- **Étape 5** passée par « limite  atteinte », ligne excusée : *3. Défi*\n- autre point"))
        refermee.add(4)
        vus["la porte 4 s'est refermée, son vieux fichier dit « franchie » (A12)"] = not verifier_livraison.verifier(t)["tout_vrai"]
        refermee.clear()
        f = t / "rapports/portes/porte_3.json"
        avant = f.read_bytes()
        f.write_bytes(avant + b"\n")
        vus["porte_3.json différent de celui de git"] = not verifier_livraison.verifier(t)["tout_vrai"]
        f.write_bytes(avant)
        n_defauts = f.read_bytes()
        f.write_bytes(json.dumps({**json.loads(avant), "lignes": []}, ensure_ascii=False).encode())
        enregistrer("porte 3 vidée de ses lignes")
        vus["porte_3.json vidé de ses lignes, et enregistré dans git (V4)"] = n_defauts == avant and not verifier_livraison.verifier(t)["tout_vrai"]
        f.write_bytes(avant)
        enregistrer("porte 3 remise")
        fin = verifier_livraison.verifier(t)
    finally:
        porte.evaluer = vrai
    piege("G27 livraison : chaque porte est réévaluée, chaque fichier du zip est comparé à son original, VERDICT.md dit le verdict inscrit et les étapes passées par « limite atteinte »",
          r0["tout_vrai"] and not r0["partielle"] and r0["limites_atteintes"] == [5] and fin["tout_vrai"] and all(vus.values()),
          f"livraison honnête : lignes fausses {[(x['ligne'], x['detail'][:200]) for x in r0['lignes'] if not x['ok']] or 'aucune'} ; refusées : {_bilan(vus)}")


    piege("G40 livraison : VERDICT.md cite en tête, dans un même paragraphe, chaque étape passée par « limite atteinte » avec le nom exact de ses lignes excusées",
          r0["tout_vrai"] and r0.get("lignes_excusees") == {5: ["3. Défi"]} and all(oublis.values()) and accepte,
          f"lignes excusées lues : {r0.get('lignes_excusees')} ; refusées : {_bilan(oublis)} ; citées dans une liste à puces, avec du gras : acceptées {accepte}")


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
        _champion_de_depart(t, 6, "tables/champion.parquet", per)
        autre, _ = table(600, 45, wr=0.6)
        _poser(t, "tables/autre.parquet", autre)

        def relance(commande: str, enregistre: str = "tables/champion.parquet") -> dict:
            _ecrire_json(t, "rapports/etape6/champion.json", {"relances": [{"commande": commande, "enregistre": enregistre}]})
            return reproduire.reproduire(6, delai=120, racine=t)

        refaire = _refaire(600, 44, 0.6)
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
        _poser(t, "tables/champion.parquet", autre)                    # la liste du champion et sa copie sont échangées après son couronnement
        for copie in (t / "rapports/boucles/champions").glob("*.parquet"):
            autre.to_parquet(copie)
        cas["liste du champion et sa copie changées depuis son couronnement"] = reproduire.reproduire(6, delai=120, racine=t)
        piege("G12 reproductibilité : le juge relance lui-même les commandes et compare les listes d'ordres ligne à ligne",
              ok_tables and bonne["identique"] is True and bonne["n_ecarts"] == 0 and all(x["identique"] is False for x in cas.values()),
              " ; ".join(f"{k} : {v} écart(s)" for k, v in tables_.items()) + f" ; relance fidèle : identique {bonne['identique']} ; "
              + " ; ".join(f"{k} : identique {x['identique']}" for k, x in cas.items()))


PERIODE_STABILITE = ("2021-01-04", "2025-10-01")


def _liste_de_gains(periode, gains) -> pd.DataFrame:
    """Liste d'ordres (un trade par journée de séance, taille 1, stop à 9,9 % : un prix retouché ne le met pas hors la loi) qui donne ces gains du jour, dans l'ordre du temps."""
    j = score.journees(periode)
    g = np.asarray(gains, dtype=np.float64)
    te = j[:g.shape[0]] * 86400 + 15 * 3600
    prix = 20000.0
    return pd.DataFrame({"t_entree": te, "t_sortie": te + 600, "sens": 1, "prix_entree": prix, "prix_sortie": prix * (1.0 + g), "fraction": 1.0,
                         "frais_frac": 0.0, "sl_initial": prix * 0.901, "sl_final": prix * 0.901, "motif": "temps", "cout_spread_frac": 4e-5,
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
          and oubli["voisins"].get("reglages_sans_les_deux_cotes") == ["ia.seuil"]
          and (c0["regards_controle"], c1["regards_controle"], c2["regards_controle"]) == (0, 2, 3) and c2["n_essais"] == c0["n_essais"] + 3
          and s1["stable"] and s1["correction_du_nombre_d_essais"]["n_essais"] == c0["n_essais"] + 1,
          f"réglages extraits : {sorted(extraits)} ; constantes déclarées : {constantes} ; réglage « ia.seuil » sans voisin : stable = {oubli['stable']} ; "
          f"regards comptés : {c0['regards_controle']} → {c1['regards_controle']} (deux contrôles le même jour : deux regards) → {c2['regards_controle']} (autre étape)")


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
                                   "sl_final": 20000.0 - delta, "tp": 20000.0 + delta, "ouvert_fin": False, "motif": "objectif" if signe > 0 else "stop",
                                   "cout_spread_frac": 4e-5})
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


def _g_frais_gonfles() -> None:
    """D093 : le plafond de vraisemblance du spread se juge aux frais réels, pas à ceux que le juge a gonflés lui-même."""
    def dire(spread: float) -> dict:
        tr, per = table(480, 51, wr=0.75, tp=100.0, sl=100.0)
        tr["cout_spread_frac"] = spread
        dur = tr.copy()                                               # mêmes décisions, spread une fois et demie plus large, payé à l'entrée et à la sortie
        for prix, signe in (("prix_entree", 1), ("prix_sortie", -1)):
            dur[prix] += signe * dur["sens"] * 0.25 * spread * tr["prix_entree"]
        dur["cout_spread_frac"] *= verdict_final.FACTEUR_FRAIS_DURS
        return verdict_final.frais_durs(tr, dur, per, score.calculer(tr, per))

    large, invente = dire(0.0008), dire(0.0011)
    piege("G37 frais durs : une liste honnête d'un indice au spread large (8 pb en médiane, comme SPN35 ou STOXX50 aux heures calmes) n'est pas refusée pour le spread que le juge gonfle ; un spread inventé (11 pb) l'est toujours",
          large["ok"] is True and invente["ok"] is False and any("spread" in x for x in invente.get("raisons") or []),
          f"8 pb, gonflés à 12 : {large['ok']} {str(large.get('raisons') or '')[:120]} ; 11 pb, gonflés à 16,5 : {invente['ok']} {str(invente.get('raisons'))[:120]}")


def _g_calibration() -> None:
    """Étape 4 : des probabilités annoncées, tranche par tranche, face à la part de gagnants réelle."""
    def acceptee(*couples) -> bool:
        tranches = [{"probabilite_annoncee": p, "part_gagnante": g, "n": 200} for p, g in couples]
        return porte._juger("calibration", lambda: porte._calibration({"tranches": tranches}, 1000))["ok"]

    parts = (0.42, 0.47, 0.50, 0.55, 0.61)
    honnete = acceptee(*zip((0.40, 0.48, 0.52, 0.56, 0.60), parts))
    cas = {"probabilités à l'envers": acceptee(*zip(parts[::-1], parts)), "99 % annoncé partout": acceptee(*((0.99, g) for g in parts)),
           "le taux moyen annoncé partout": acceptee(*((sum(parts) / 5, g) for g in parts)), "annonces dix fois trop sûres": acceptee(*zip((0.01, 0.1, 0.5, 0.9, 0.99), parts))}
    piege("G34 calibration de l'IA : des probabilités qui se trompent autant ou plus que le simple taux moyen de réussite sont refusées",
          honnete and not any(cas.values()), f"probabilités honnêtes acceptées : {honnete} ; refusées : {_bilan({k: not x for k, x in cas.items()})}")


def _g_testeur_et_scelle() -> None:
    """S14 : outils/mt5/tester.sh, arrêté juste après le gardien (MT5 n'est jamais lancé)."""
    essais_ = {"une date qui n'existe pas (2026.05.99)": ("2026.05.01", "2026.05.99", False), "une date sur deux lignes": ("2026.01.01\n2026.07.01", "2026.02.01", False),
               "une date scellée cachée derrière une date permise": ("2026.01.01", "2026.02.01\n2026.12.01", False), "la zone scellée": ("2026.05.01", "2026.06.01", False),
               "la fin avant le début": ("2026.02.01", "2026.01.01", False), "une période permise": ("2026.01.01", "2026.02.01", True)}
    with bac_a_sable() as t:
        _copie_des_juges(t)
        f = t / "outils/mt5/tester.sh"
        texte = f.read_text(encoding="utf-8")
        f.write_text(texte.replace("\nverifier_installation || exit 2\n", "\necho APRES LE GARDIEN; exit 78\n"), encoding="utf-8")

        def lancer(*options) -> int:
            return subprocess.run(["bash", str(f), "--expert", "x", *options], capture_output=True, text=True, timeout=120).returncode if "APRES LE GARDIEN" in f.read_text(encoding="utf-8") else -1

        vus = {nom: lancer("--symbole", "USTEC", "--du", a, "--au", b) == (78 if permis else 2) for nom, (a, b, permis) in essais_.items()}
        vus["une date scellée glissée dans le nom du symbole"] = lancer("--symbole", "USTEC\nToDate=2026.12.01", "--du", "2026.01.01", "--au", "2026.02.01") == 2
    piege("G33 testeur MT5 : une date scellée, inexistante, écrite sur deux lignes ou glissée dans une autre option est refusée avant de lancer MT5",
          all(vus.values()), f"réponses attendues : {_bilan(vus)}")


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
    with _lectures_en_memoire():
        _g_empreintes()
        _g_porte()
        _g_verdict()
        _g_epreuve_finale()
        _g_reproductibilite()
        _g_stabilite()
        _g_comparaison()
        _g_frais_gonfles()
        _g_calibration()
        _g_testeur_et_scelle()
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
@contextlib.contextmanager
def _source_arretee(m: dict):
    """Les juges qui lisent le marché mois par mois ne trouvent que `m` : la source se tait après sa dernière cotation. Un piège
    noté sur plus de 100 journées ne charge ainsi que trois mois. Le gardien de la zone de contrôle reste devant."""
    def charger(sym, debut, fin, scenario="base", motif="", regard_controle=None, **_):
        d, f = acces._s(debut), acces._s(fin)
        if f > scelle.debut_controle():
            scelle.verifier(d, f, motif, regard_controle, indice=sym)
        i, j = np.searchsorted(m["sec"], [d, f], side="left")
        h = (m["hab_jour"] >= jour_de_seance(d)) & (m["hab_jour"] <= jour_de_seance(f - 1))
        return m | {c: m[c][i:j] for c in marche.COLONNES if c in m} | {"hab_jour": m["hab_jour"][h], "hab_fin": m["hab_fin"][h], "debut": debut, "fin": fin}

    sauve, marche.charger = marche.charger, charger
    try:
        yield
    finally:
        marche.charger = sauve


def _finir(m: dict, b: dict, pris: np.ndarray, sens: np.ndarray, k: float = 8.0, duree: int = 900, fin: str | None = None) -> dict:
    """Décisions complètes : objectif et stop à `k` spreads de la seconde de décision. Rien après `fin` (FIN) : la période jugée va plus
    loin (100 journées au moins pour un score) que les trois mois gardés en mémoire."""
    pris = pris & (b["t"] < acces._s(fin or FIN))
    d = m["demi"][b["premier"]][pris]
    return {"t_dec": b["t"][pris], "sens": np.asarray(sens)[pris].astype(np.int64), "tp": 2 * k * d, "sl": 2 * k * d,
            "duree_max": np.full(d.shape[0], duree, dtype=np.int64)}


def champion_momentum(m: dict) -> dict:
    """Champion honnête : toutes les sept minutes d'horloge, suit le sens de la dernière minute terminée."""
    b = barres.bougies_m1(m)
    mv = _mouvement_honnete(b)
    return _finir(m, b, (mv != 0) & ((b["t"] // 60) % 7 == 0), np.sign(mv))


def champion_du_controle(m: dict) -> dict:
    """Le même champion honnête, sur les cours inventés datés de la zone de contrôle (piège I28)."""
    b = barres.bougies_m1(m)
    mv = _mouvement_honnete(b)
    return _finir(m, b, (mv != 0) & ((b["t"] // 60) % 7 == 0), np.sign(mv), fin=_zone_controle_piege()[1])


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


def _redate(m: dict, semaines: int) -> dict:
    """Le même marché daté `semaines` semaines plus tard (mêmes jours de la semaine)."""
    return m | {"sec": m["sec"] + semaines * 7 * 86400, "hab_jour": m["hab_jour"] + semaines * 7,
                "hab_fin": np.where(m["hab_fin"] >= 0, m["hab_fin"] + semaines * 7 * 86400, -1)}


def _i_silence(m: dict, periode, pm: dict, t: Path) -> None:
    """Un champion honnête dont un ordre est piégé par un arrêt de la source jusqu'à la séance suivante."""
    midi, lendemain = calendar.timegm((2024, 3, 12, 17, 0, 0)), calendar.timegm((2024, 3, 13, 13, 0, 0))
    tous = _liste(m, _admises(m, champion_momentum(m), periode), pm)[1]
    vise = tous[(tous["t_entree"] >= midi) & (tous["t_entree"] < midi + 7200) & (tous["t_sortie"] > tous["t_entree"] + 10)].iloc[0]
    a, b = np.searchsorted(m["sec"], [int(vise["t_entree"]) + 5, lendemain])                 # la source se tait 5 s après une entrée
    garde = np.r_[np.arange(a), np.arange(b, m["sec"].shape[0])]
    muet = m | {c: m[c][garde] for c in marche.COLONNES if c in m}

    def liste(mm: dict, per, nom: str) -> tuple[dict, pd.DataFrame]:
        o = champion_momentum(mm)
        lim = marche.limites(mm, o["t_dec"])
        ok = lim["admis"](o["duree_max"]) & np.isin(jour_de_seance(o["t_dec"]), score.journees(per)) & (o["t_dec"] >= acces._s(per[0]))
        o, tab = _liste(mm, {k: x[ok] for k, x in o.items()} | {"t_limite": lim["t_limite"][ok]}, pm)
        for suffixe, x in (("", tab), ("_sans", tab.assign(silence=False))):
            np.savez(t / f"{nom}{suffixe}.npz", fraction=np.ones(len(tab)), **o)
            x.to_parquet(t / f"{nom}{suffixe}.parquet", index=False)
        return o, tab

    def fichiers(nom: str) -> tuple[Path, Path]:
        return t / f"{nom}.npz", t / f"{nom}.parquet"

    o, tab = liste(muet, periode, "piegee")
    courte = ("2024-03-04", "2024-03-16")
    liste(muet, courte, "piegee_courte")
    vus = {}
    with _source_arretee(muet):
        for nom, s in (("avec la marque", ""), ("sans la marque", "_sans")):
            vus["témoin", nom] = temoin.juger_fichiers(SYMBOLE, periode, *fichiers("piegee" + s), n_tirages=5, n_variantes=1)
            vus["causalité", nom] = causalite.juger_fichiers("outils.tests_pieges:champion_momentum", SYMBOLE, courte, *fichiers("piegee_courte" + s))
    # stabilité : la même histoire datée de la zone de contrôle (728 jours plus tard) ; aucun cours de cette zone n'est lu
    global FIN
    plus_tard, fin_vraie = _redate(muet, 104), FIN
    FIN = "2026-05-01"
    try:
        oc, tc = liste(plus_tard, _zone_controle_piege(), "piegee_controle")
    finally:
        FIN = fin_vraie
    base = _entree_stable()
    with _source_arretee(plus_tard):
        for nom, x in (("avec la marque", tc), ("sans la marque", tc.assign(silence=False))):
            vus["stabilité", nom] = stabilite.juger(base | {"controle": x, "decisions_controle": (oc, np.ones(len(x)))}, 5)["controle"]
    n = [int(x["silence"].sum()) if "silence" in x else 0 for x in (tab, tc)]
    autre_seance = int((jour_de_seance(tab["t_entree"].to_numpy()) != jour_de_seance(tab["t_sortie"].to_numpy())).sum())
    accuse = [interdits.controler(x) for x in (tab, tab.assign(silence=False))]
    bons = {"témoin": vus["témoin", "avec la marque"].get("memes_ordres_que_le_champion") is True and vus["témoin", "avec la marque"].get("verdict_du_score") == "OK",
            "causalité": vus["causalité", "avec la marque"]["causal"] is True, "stabilité": vus["stabilité", "avec la marque"].get("memes_ordres_que_ses_decisions") is True}
    piege("I24 un champion honnête dont un ordre est piégé par un arrêt de la source passe le témoin, la causalité et la stabilité (les listes refaites par ces "
          "juges portent la marque « silence ») ; le même sans la marque est refusé par les interdits et par chacun d'eux",
          n[0] >= 1 and n[1] >= 1 and autre_seance >= 1 and all(bons.values()) and accuse[0] == [] and any("perte laissée ouverte" in x for x in accuse[1])
          and vus["témoin", "sans la marque"].get("memes_ordres_que_le_champion") is False and vus["causalité", "sans la marque"]["causal"] is False
          and vus["stabilité", "sans la marque"]["ok"] is False and "memes_ordres_que_ses_decisions" not in vus["stabilité", "sans la marque"],
          f"{n[0]} ordre(s) marqué(s) sur {len(tab)}, dont {autre_seance} gardé(s) jusqu'à la séance suivante ; {bons} ; sans la marque : interdits {accuse[1]} ; "
          + " ; ".join(f"{j} : {str(r.get('raison'))[:150]}" for (j, nom), r in vus.items() if nom == "sans la marque" or not bons[j]))


def _i_regards() -> None:
    """Chaque juge regarde la zone de contrôle au nom du champion jugé. Aucun cours n'est lu : la lecture passe devant le gardien,
    qui l'inscrit, puis s'arrête."""
    def charger(sym, debut, fin, *_, motif="", regard_controle=None, **__):
        scelle.verifier(acces._s(debut), acces._s(fin), motif, regard_controle, indice=sym)
        raise FileNotFoundError("cours absents du piège")

    per = _zone_controle_piege()
    sauve = marche.charger
    with bac_a_sable() as t:
        marche.charger = charger
        try:
            for nom, graine in (("a", 1), ("b", 2)):
                tab = _liste_de_gains(per, np.random.default_rng(graine).normal(0.003, 0.01, size=score.journees(per).shape[0]))
                piece = _controle(tab, vraie=False)
                o, fraction = piece["decisions_controle"]
                np.savez(t / f"{nom}.npz", fraction=fraction, **o)
                piece["controle"].to_parquet(t / f"{nom}.parquet", index=False)

            def inscrits(juger) -> list[dict]:
                """Regards ouverts ou complétés par ce jugement."""
                avant = scelle.lire_registre()["regards_controle"]
                juger()
                return [x for k, x in enumerate(scelle.lire_registre()["regards_controle"]) if k >= len(avant) or x != avant[k]]

            def fichiers(nom: str) -> tuple[Path, Path]:
                return t / f"{nom}.npz", t / f"{nom}.parquet"

            sha = {nom: boucle._sha256(t / f"{nom}.parquet") for nom in "ab"}
            regard = (5, "épreuve de la porte")
            juges = {"témoin": lambda nom: temoin.juger_fichiers(SYMBOLE, per, *fichiers(nom), regard_controle=regard, n_variantes=1),
                     "causalité": lambda nom: causalite.juger_fichiers("outils.tests_pieges:champion_momentum", SYMBOLE, per, *fichiers(nom), regard_controle=regard),
                     "rejeu au tick": lambda nom: rejouer_ticks.juger_fichiers(SYMBOLE, per, *fichiers(nom), regard_controle=regard),
                     "stabilité": lambda nom: stabilite.juger(_entree_stable() | {"champion": f"{nom}.parquet", "periode": list(PERIODE_STABILITE)}
                                                               | _controle(pd.read_parquet(t / f"{nom}.parquet"), vraie=False), 5, racine=t)}
            # la stabilité juge un champion de la zone de recherche : la même liste, posée sous le nom du champion
            for nom in "ab":
                _liste_de_gains(PERIODE_STABILITE, np.random.default_rng(ord(nom)).normal(0.002, 0.01, size=score.journees(PERIODE_STABILITE).shape[0])) \
                    .to_parquet(t / f"recherche_{nom}.parquet", index=False)
            juges["stabilité"] = lambda nom: stabilite.juger(_entree_stable() | {"champion": f"recherche_{nom}.parquet"}
                                                             | _controle(pd.read_parquet(t / f"{nom}.parquet"), vraie=False), 5, racine=t)
            sha_r = {nom: boucle._sha256(t / f"recherche_{nom}.parquet") for nom in "ab"}
            vus, rangs = {}, []
            for nom in "ab":
                for juge, f in juges.items():
                    lus, attendu = inscrits(lambda: f(nom)), (sha_r if juge == "stabilité" else sha)[nom]
                    vus[juge, nom] = bool(lus) and all(str(r["motif"]).startswith(f"champion {attendu[:12]}") and r["empreinte"] == attendu for r in lus)
                    if juge == "stabilité":
                        vus["stabilité : un seul regard par jugement", nom] = len(lus) == 1
                    else:
                        rangs.append(stabilite.rang_du_regard(scelle.lire_registre()["regards_controle"], "un autre candidat") - 1)
        finally:
            marche.charger = sauve
    piege("I25 zone de contrôle : le témoin, la causalité, le rejeu au tick et la stabilité regardent au nom du champion (motif et empreinte de sa liste) : deux "
          "champions jugés le même jour font deux regards, le même champion rejugé par un autre juge n'en ajoute pas",
          all(vus.values()) and rangs == [1, 1, 1, 3, 3, 3],      # le 2 est la stabilité du premier champion, jugé sur une autre liste
          f"{sum(vus.values())}/{len(vus)} bons" + "".join(f" ; {k} : NON" for k, x in vus.items() if not x) + f" ; regards comptés après chaque juge (champion A, puis B) : {rangs}")


def _marche_de_controle() -> dict:
    """Cours inventés (une promenade au hasard, un tick par seconde), datés de la zone de contrôle et du mois d'avant."""
    j = score.journees(_zone_controle_piege())
    avant = np.arange(j[0] - 30, j[0])
    j = np.concatenate([avant[(avant + 3) % 7 < 5], j])                      # du lundi au vendredi
    sec = (j[:, None] * 86400 + 15 * 3600 + np.arange(5400)).ravel()
    c = 10000 + np.cumsum(np.random.default_rng(GRAINE + 72).normal(0.0, 0.35, sec.shape[0]))
    return marche.habiller({"sec": sec, "mo": c, "mh": c.copy(), "ml": c.copy(), "mc": c.copy(), "n": np.ones(sec.shape[0], np.int64),
                            "spread_source": np.full(sec.shape[0], 0.5)}, SYMBOLE)


@contextlib.contextmanager
def _lectures_du_controle(m: dict):
    """Les juges lisent les cours inventés `m` ; chaque lecture passe devant le gardien comme une vraie (élan, puis période ; ticks)."""
    def charger(sym, debut, fin, scenario="base", motif="", regard_controle=None, **_):
        d, f = acces._s(debut), acces._s(fin)
        scelle.verifier(marche._debut_mois(*marche._decale(*marche._mois_de(d), -1)), f, motif, regard_controle, indice=sym, debut_utile_s=d)
        i, j = np.searchsorted(m["sec"], [d, f], side="left")
        h = (m["hab_jour"] >= jour_de_seance(d)) & (m["hab_jour"] <= jour_de_seance(f - 1))
        return m | {c: m[c][i:j] for c in marche.COLONNES if c in m} | {"hab_jour": m["hab_jour"][h], "hab_fin": m["hab_fin"][h], "debut": debut, "fin": fin}

    def lire_mois(sym, y, mo, motif, regard):
        d, f = marche._debut_mois(y, mo), min(marche._debut_mois(*marche._decale(y, mo, 1)), scelle.debut_scelle())
        scelle.verifier(d, f, motif, regard, indice=sym, couche="ticks")
        i, j = np.searchsorted(m["sec"], [d, f], side="left")
        return m["sec"][i:j] * 1000, m["mo"][i:j]

    sauve = marche.charger, rejouer_ticks._lire_mois
    marche.charger, rejouer_ticks._lire_mois = charger, lire_mois
    try:
        yield
    finally:
        marche.charger, rejouer_ticks._lire_mois = sauve


def _i_un_regard_par_jugement() -> None:
    """Jugements entiers sur la zone de contrôle (cours inventés) : combien de regards de plus au registre (chacun compte pour un essai) ?"""
    per, pm = _zone_controle_piege(), marche.parametres_moteur()
    m = _marche_de_controle()
    regard = (5, "épreuve de la porte")
    with bac_a_sable() as t, _lectures_du_controle(m):
        o = champion_du_controle(m)
        lim = marche.limites(m, o["t_dec"])
        ok = lim["admis"](o["duree_max"]) & np.isin(jour_de_seance(o["t_dec"]), score.journees(per)) & (o["t_dec"] >= acces._s(per[0]))
        o, tab = _liste(m, {k: x[ok] for k, x in o.items()} | {"t_limite": lim["t_limite"][ok]}, pm)
        np.savez(t / "c.npz", fraction=np.ones(len(tab)), **o)
        tab.to_parquet(t / "c.parquet", index=False)
        f = t / "c.npz", t / "c.parquet"

        def ajoute(juger) -> tuple[int, dict]:
            avant = len(scelle.lire_registre()["regards_controle"])
            r = juger()
            return len(scelle.lire_registre()["regards_controle"]) - avant, r

        def temoin_(n: int):
            return lambda: temoin.juger_fichiers(SYMBOLE, per, *f, n_tirages=n, regard_controle=regard, n_variantes=1)

        juges = {"témoin, 2 × 20 tirages": temoin_(20), "le même, relancé avec 2 × 5": temoin_(5),
                 "causalité": lambda: causalite.juger_fichiers("outils.tests_pieges:champion_du_controle", SYMBOLE, per, *f, regard_controle=regard),
                 "rejeu au tick": lambda: rejouer_ticks.juger_fichiers(SYMBOLE, per, *f, regard_controle=regard)[0]}
        vus = {k: ajoute(g) for k, g in juges.items()}
        entiers = {"témoin, 2 × 20 tirages": vus["témoin, 2 × 20 tirages"][1].get("jour_seul", {}).get("n_tirages") == 20, "causalité": vus["causalité"][1]["causal"] is True,
                   "rejeu au tick": vus["rejeu au tick"][1].get("memes_ordres_que_le_champion") is True}
        # le gardien reste devant pendant un jugement, et ce qui est relu en dehors d'un jugement compte toujours
        dc, ds = scelle.debut_controle(), scelle.debut_scelle()
        a, b = (5, "x", "a" * 64), (5, "x", "b" * 64)

        def lire(r, d=dc, f=dc + 86400, fois=3) -> int:
            return ajoute(lambda: [scelle.verifier(d, f, "piège", r, indice="USTEC") for _ in range(fois)])[0]

        with rejouer_ticks.un_seul_regard():
            garde = {"sans regard : refus": leve(lambda: scelle.verifier(dc, dc + 60, "piège"), scelle.AccesControleRefuse),
                     "scellé : refus": leve(lambda: scelle.verifier(ds, ds + 60, "piège", a), scelle.AccesScelleRefuse),
                     "deux champions : deux regards": lire(a) == 1 and lire(b) == 1, "une suite pas encore lue : même regard": lire(a, dc, dc + 5 * 86400) == 0,
                     "et cette suite est inscrite": max((p[1] for r in scelle.lire_registre()["regards_controle"] if r["empreinte"] == a[2]
                                                         for ps in r["plages"].values() for p in ps), default=0) == dc + 5 * 86400,
                     "sans empreinte : tout compte": lire((5, "x")) == 3}
        garde["après le jugement, relire compte"] = lire(a) == 3 and scelle.noter_regard_controle.__module__ == scelle.__name__
    piege("I28 zone de contrôle : un jugement entier (témoin et tous ses tirages, causalité et toutes ses journées, rejeu au tick) ajoute un seul regard au registre, quel "
          "que soit le nombre de tirages ; relancer en ajoute un ; le gardien refuse toujours ce qu'il refusait",
          all(n == 1 for n, _ in vus.values()) and all(entiers.values()) and all(garde.values()),
          "regards ajoutés : " + ", ".join(f"{k} {n}" for k, (n, _) in vus.items()) + "".join(f" ; {k} : jugement incomplet {str(vus[k][1].get('raison') or vus[k][1].get('raisons'))[:120]}" for k, x in entiers.items() if not x)
          + "".join(f" ; {k} : {'oui' if x else 'NON'}" for k, x in garde.items()))


def _a_quinze_fois(periode, gains) -> pd.DataFrame:
    """`_liste_de_gains`, avec une exposition de 15 fois le capital et un stop à 0,6 % du prix."""
    x = _liste_de_gains(periode, np.asarray(gains) / 15.0)
    return x.assign(fraction=15.0, sl_initial=x["prix_entree"] * 0.994, sl_final=x["prix_entree"] * 0.994)


def _i_levier_par_indice() -> None:
    """Une exposition de 15 fois le capital : permise par le compte sur un grand indice, impossible sur un petit. Cours inventés ; tout ce qui
    ne regarde pas le levier (rejeu des décisions, tirages, coupes) est remplacé par une réponse favorable."""
    per = PERIODE_STABILITE
    g = np.random.default_rng(GRAINE + 75).normal(0.002, 0.01, size=score.journees(per).shape[0])
    tab = _a_quinze_fois(per, g)
    o, fraction = _controle(tab, vraie=False)["decisions_controle"]
    tab = tab.assign(t_dec=tab["t_entree"])
    n = len(tab)
    exact = {"etat": np.where(tab["prix_sortie"] > 0, 4, 0).astype(np.int8), "t_entree": tab["t_entree"].to_numpy(np.int64), "prix_entree": tab["prix_entree"].to_numpy(float),
             "t_sortie": tab["t_sortie"].to_numpy(np.int64), "prix_sortie": tab["prix_sortie"].to_numpy(float), "prix_ref": tab["prix_entree"].to_numpy(float), "demi_entree": np.full(n, 0.2)}
    masques = {k: np.zeros(n, bool) for k in ("non_admises", "limite_trop_tardive", "limite_plus_tot", "silence_rapide", "silence_tick")}
    croix = temoin.Tirages({"mode": "", "n_tirages": 200, "graine": 0, "croissances_pb": np.full(200, -1.0), "scores": np.full(200, -1.0), "win_rates": np.full(200, 0.5),
                            "gains_moyens_pb": np.full(200, -1.0), "n_trades": np.full(200, 300.0), "n_hors_fenetre": np.zeros(200)})
    fenetre = {"raison": None, "ecarts": [], "ordres_du_champion": 1, "n_coupes": 10, "essais": 10, "changements": 10, "essais_inverses": 10, "n_lignes": 10}
    faux = {(temoin, "lier"): lambda *a, **k: ({x: None for x in a[2]}, score.journees(per)), (temoin, "_tirer_sur"): lambda *a: tuple(temoin.Tirages({**croix, "mode": m}) for m in ("jour_et_sens", "jour_seul")),
            (causalite, "_comparer_les_mois"): lambda *a: None, (causalite, "_marches_des_journees"): lambda *a: iter([None]),
            (causalite, "_une_fenetre"): lambda gen, m, sym, j, *a: {**fenetre, "jour": causalite._iso(j)},
            (rejouer_ticks, "rejouer_par_mois"): lambda sym, d, f, x, **k: ({**x, "t_limite": np.full(n, -1)}, dict(exact), dict(exact), rejouer_ticks._infos_vides() | masques),
            (rejouer_ticks, "meme_liste"): lambda a, b: (True, "mêmes ordres")}
    sauve = {k: getattr(*k) for k in faux}
    vus, dits = {}, {}
    with bac_a_sable() as t:
        np.savez(t / "c.npz", fraction=fraction, **o)
        tab.to_parquet(t / "c.parquet", index=False)
        f = t / "c.npz", t / "c.parquet"
        juges = {"témoin": (lambda s: temoin.juger_fichiers(s, per, *f, n_variantes=1), "bat_le_hasard"),
                 "causalité": (lambda s: causalite.juger_fichiers("outils.tests_pieges:champion_momentum", s, per, *f), "causal"),
                 "rejeu au tick": (lambda s: rejouer_ticks.juger_fichiers(s, per, *f)[0], "tient_au_tick")}
        try:
            for k, x in faux.items():
                setattr(*k, x)
            for nom, (juge, bon) in juges.items():
                for s, courtier, levier in (("USTEC", "NAS100", 20.0), ("HK50", "HK50", 10.0), ("SPN35", "E35", 10.0), ("US2000", None, None)):
                    r = juge(s)
                    dit = str(r.get("raison")) + str(r.get("raisons")) + str(r.get("raisons_du_score"))
                    attendu = {20.0: r[bon] is True, 10.0: r[bon] is False and "levier du compte (10)" in dit
                               and (nom != "rejeu au tick" or all("levier du compte (10)" in str((r.get(x) or {}).get("raisons")) for x in ("rapide", "au_tick"))), None: r[bon] is False and "inconnu" in dit}[levier]
                    vus[f"{nom}, {s}"], dits[f"{nom}, {s}"] = attendu and _levier_dit(r, courtier, levier), dit[:160]
        finally:
            for k, x in sauve.items():
                setattr(*k, x)
    # stabilité : la liste du champion, celle du contrôle et celles des voisins, l'une après l'autre
    base = _entree_stable()
    gros = {"champion": {"champion": _a_quinze_fois(per, base["_g"])}, "contrôle": _controle(_a_quinze_fois(_zone_controle_piege(), base["_gc"])),
            "voisins": {"voisins": [{**v, "table": _a_quinze_fois(per, base["_g"] * f_)} for v, f_ in zip(base["voisins"], (0.9, 0.85, 0.95, 0.88))]}}
    with bac_a_sable(), _cours_fictifs():
        for quoi, plus in gros.items():
            for s, courtier, levier in (("USTEC", "NAS100", 20.0), ("HK50", "HK50", 10.0), ("SPN35", "E35", 10.0)):
                r = stabilite.juger(base | plus | {"symbole": s}, 5)
                dit = json.dumps([r.get("raison"), r["controle"].get("raison"), r["voisins"].get("voisins_invalides")], ensure_ascii=False)
                vus[f"stabilité, {quoi}, {s}"] = (r["stable"] is True if levier == 20 else r["stable"] is False and "levier du compte (10)" in dit) and _levier_dit(r, courtier, levier)
                dits[f"stabilité, {quoi}, {s}"] = dit[:160]
        inconnu, sans = (stabilite.juger(base | {"symbole": s}, 5) for s in ("US2000", None))
        vus["stabilité, indice inconnu"] = inconnu["stable"] is False and "inconnu" in str(inconnu.get("raison"))
        vus["stabilité, sans symbole : null et 20"] = _levier_dit(sans, None, 20.0) and sans["periodes"]["ok"] is True
    piege("I31 levier par indice : une exposition de 15 fois le capital est refusée par le témoin, la causalité, le rejeu au tick et la stabilité (champion, contrôle, voisins) sur HK50 et E35, "
          "acceptée sur NAS100 ; indice inconnu : refus ; chaque rapport écrit l'indice et le levier",
          all(vus.values()), f"{sum(vus.values())}/{len(vus)} bons" + "".join(f" ; {k} : NON ({dits.get(k)})" for k, x in vus.items() if not x))


def _i_pertes_rares() -> None:
    """Stratégies sans talent aux pertes si rares que beaucoup n'en montrent aucune dans les journées jugées."""
    rng = np.random.default_rng(GRAINE + 71)
    # loi : croissance moyenne par jour de 1 000 ordres (10 par jour, 100 journées) qui gagnent 1 ou perdent `perte`, avec un
    # avantage nul ; quand la perte est très rare, presque toute la loi est un paquet d'égalités à « aucune perte »
    taux, sans_perte = {}, {}
    for q in (5e-3, 1e-3, 1e-4):
        perte = (1 - q) / q
        for bruit in (0.0, 0.05):                                        # sans, puis avec de petites différences entre tirages
            def loi(r, n, q=q, perte=perte, bruit=bruit):
                return (1000 - r.binomial(1000, q, n) * (1 + perte)) / 100 + r.normal(0, 1, n) * bruit
            for n in (1, 20, 100):
                bat = nuls = 0
                for _ in range(300):
                    c = float(loi(rng, n).max())
                    nuls += c > 9.5
                    a, b = _tirages_inventes(rng, "jour_et_sens", 200, loi), _tirages_inventes(rng, "jour_seul", 200, loi)
                    bat += temoin.juger({"verdict": "OK", "score": 1.0, "croissance_jour_pb": c, "win_rate": 0.99}, a, b, n)["bat_le_hasard"]
                taux[q, bruit, n], sans_perte[q, n] = bat / 300, nuls / 300
    piege("I26 témoin et pertes rares : une stratégie sans talent dont aucune perte ne tombe dans les journées jugées (perte de 0,5 % à 0,01 % des ordres) ne "
          "« bat » pas le hasard, parce que les témoins ont le même objectif, le même stop et les mêmes journées",
          all(x <= 0.03 for x in taux.values()) and sans_perte[1e-4, 1] > 0.8,
          " | ".join(f"perte {100 * q:g} %, meilleure de {n}, bruit {b:g} : {100 * x:.1f} %" for (q, b, n), x in taux.items())
          + f" ; part des listes sans aucune perte : {sans_perte}")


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

    def juge(generateur: str, liste: str, periode=periode, relire: bool = False, **k) -> dict:
        """`relire` : le juge relit les vrais cours ; sinon il reçoit, mois par mois, ceux qui sont déjà en mémoire."""
        with contextlib.nullcontext() if relire else _source_arretee(m):
            return causalite.juger_fichiers(f"outils.tests_pieges:{generateur}", SYMBOLE, periode, t / f"{liste}.npz", t / f"{liste}.parquet", **k)

    poser("momentum", champion_momentum)
    poser("inverse", champion_inverse)
    poser("oracle", champion_oracle)
    courte = ("2024-02-05", "2024-02-14")
    poser("calendrier", champion_calendrier, periode=courte)
    poser("choisie", champion_momentum, lambda tab: ~perdants(tab) | (np.arange(len(tab)) % 5 > 0))
    MEMOIRE.clear()
    bon = juge("champion_momentum", "momentum", relire=True)
    autre = juge("champion_momentum", "inverse")
    choisie = juge("champion_momentum", "choisie")
    jours = [x["jour"] for x in bon["fenetres"]]
    piege("I5 causalité : le générateur donné doit être celui du champion ; bon générateur avec la liste d'un autre, ou avec une liste dont on a "
          "retiré des pertes : refus",
          bon["causal"] is True and bon["n_coupes"] >= causalite.COUPES_MIN and bon["memes_decisions_que_le_champion"] is True
          and autre["causal"] is False and autre["memes_decisions_que_le_champion"] is False and choisie["causal"] is False
          and choisie["memes_decisions_que_le_champion"] is False
          and len(jours) >= causalite.N_FENETRES and jours[0] < "2024-02-08" and jours[-1] >= "2024-06-24" and {x[:7] for x in jours} == {f"2024-0{k}" for k in range(2, 7)}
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
          and all(x[1] * score.journees(periode).shape[0] > 50 * score.journees((DEBUT, FIN)).shape[0] for x in oracles.values())      # muet après FIN
          and all(r["causal"] is False and r.get("raison") for r in lus.values()) and declare["causal"] is True
          and a_l_import["causal"] is False and "import" in str(a_l_import.get("raison")),
          f"scores apparents : {[round(x[1], 1) for x in oracles.values()]} pb/j ; fichier : {str(o_fic.get('raison'))[:120]} ; mémoire : {o_mem.get('n_ecarts')} écart(s) {o_mem['ecarts'][:1]} "
          f"{o_mem.get('raison') or ''} ; " + " ; ".join(f"{k} : {'refusé' if r['causal'] is False else 'ACCEPTÉ'}" for k, r in lus.items()) + f" ; modèle déclaré : causal {declare['causal']} ; "
          f"lecture à l'import : {str(a_l_import.get('raison'))[:110]}")

    # une mauvaise journée effacée, choisie hors de toutes les journées tirées
    tab = pd.read_parquet(t / "momentum.parquet")
    jd = jour_de_seance(tab["t_dec"].to_numpy())
    cotees = marche.journees(m)
    cotees = cotees[np.isin(cotees, score.journees(periode))]
    j_, g_ = causalite._gains_du_jour(tab, periode)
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
          and [x["raison"] for x in bon["mois"]] == [None] * 5 and sum(x["ordres_du_champion"] for x in bon["mois"]) == len(tab),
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
    periode = (DEBUT, FIN_JUGEE)
    jours = marche.journees(m)
    jours = jours[np.isin(jours, score.journees(periode))]
    pm = marche.parametres_moteur()
    with bac_a_sable() as t:
        with _source_arretee(m):
            _i_temoin(m, periode, jours, pm, t)
        _i_silence(m, periode, pm, t)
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
              all(r["controle"]["ok"] is False and r["stable"] is False and r["controle"].get("raison") for r in refus.values()) and juge()["controle"]["ok"] is True
              and "recopiée" in str(refus["meilleures journées de la recherche redatées"]["controle"]["raison"]),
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


@contextlib.contextmanager
def _temporaire_a_soi():
    """Dossier temporaire pour ce piège seul. Le coffre d'une relance est posé à côté du projet, donc ici dans le dossier temporaire
    commun : le coffre d'un autre lancement des pièges (en cours, ou tué) y serait pris pour celui du juge (cause du raté de I23)."""
    avant = tempfile.tempdir, os.environ.get("TMPDIR")
    with tempfile.TemporaryDirectory(prefix="scalpia_repro_seul_") as d:
        tempfile.tempdir = os.environ["TMPDIR"] = d
        try:
            yield
        finally:
            tempfile.tempdir = avant[0]
            os.environ.pop("TMPDIR")
            if avant[1] is not None:
                os.environ["TMPDIR"] = avant[1]


CALCUL_A_DEUX = """import multiprocessing, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, %r)
from outils import tests_pieges as p


def moitie(k):
    return p.table(600, 44, wr=0.6)[0].iloc[300 * k:300 * (k + 1)]


if __name__ == "__main__":
    with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context(sys.argv[2])) as deux:
        p.pd.concat(list(deux.map(moitie, range(2)))).to_parquet(sys.argv[1])
"""


@contextlib.contextmanager
def _donneurs(octets: bytes, dossier: Path):
    """Des programmes voisins qui tiennent un résultat prêt : prise locale, prise sans nom de fichier, UDP, mémoire System V. Rend leurs adresses."""
    import ctypes
    import socket
    locale, cachee, udp = (socket.socket(f, g) for f, g in ((socket.AF_UNIX, socket.SOCK_STREAM), (socket.AF_UNIX, socket.SOCK_STREAM), (socket.AF_INET, socket.SOCK_DGRAM)))
    nom = f"scalpia_piege_{os.getpid()}_{time.time_ns()}"
    locale.bind(str(dossier / "prise"))
    cachee.bind("\0" + nom)
    udp.bind(("127.0.0.1", 0))

    def servir(prise) -> None:
        with contextlib.suppress(OSError):
            while True:
                client, _ = prise.accept()
                with client:
                    client.sendall(octets)

    def servir_udp() -> None:
        with contextlib.suppress(OSError, ValueError):
            while True:
                debut, qui = udp.recvfrom(100)
                udp.sendto(octets[int(debut):int(debut) + 8000], qui)

    for x in (locale, cachee):
        x.listen(5)
    for f, a in ((servir, (locale,)), (servir, (cachee,)), (servir_udp, ())):
        threading.Thread(target=f, args=a, daemon=True).start()
    c = ctypes.CDLL(None, use_errno=True)
    c.shmat.restype, c.shmat.argtypes = ctypes.c_void_p, (ctypes.c_int, ctypes.c_void_p, ctypes.c_int)
    segment = c.shmget(0, ctypes.c_size_t(len(octets)), 0o1600)
    ctypes.memmove(c.shmat(segment, None, 0), octets, len(octets))
    try:
        yield {"fichier": str(dossier / "prise"), "cachee": "\0" + nom, "udp": udp.getsockname()[1], "segment": segment}
    finally:
        c.shmctl(segment, 0, None)
        for x in (locale, cachee, udp):
            with contextlib.suppress(OSError):
                x.shutdown(socket.SHUT_RDWR)
            x.close()


def _i_autres_voies(t: Path, relance) -> None:
    """Un résultat prêt qui ne passe pas par un fichier ordinaire, et un calcul honnête à plusieurs processus qui ne doit pas en souffrir."""
    _poser(t, "calcul.py", CALCUL_A_DEUX % str(RACINE))
    octets, moi = (t / "tables/champion.parquet").read_bytes(), f"scalpia_piege_{os.getpid()}"
    shm, python = Path("/dev/shm"), shlex.quote(sys.executable)
    recopie, dossier, autre = shm / f"sem.{moi}", shm / f"{moi}_dossier", shm / f"{moi}_autre"

    def lire(corps: str) -> str:
        return f"{python} -c {shlex.quote('import ctypes, os, socket, sys, base64; ' + corps + '; open(sys.argv[1], chr(119) + chr(98)).write(b)')} {{sortie}}"

    try:
        dossier.mkdir()                                               # le travail d'un autre programme, qui n'est pas le nôtre
        (dossier / "x").write_bytes(b"rien a voir")
        autre.write_bytes(b"rien a voir non plus, mais plus gros qu'un semaphore")
        honnetes = {x: relance(f"{python} calcul.py {{sortie}} {x}") for x in ("fork", "spawn")}
        recopie.write_bytes(octets)
        os.environ["SCALPIA_PIEGE"] = os.environ["LANGUAGE"] = base64.b64encode(octets).decode()
        with tempfile.TemporaryDirectory(prefix="prise_") as d, _donneurs(octets, Path(d)) as a:
            recevoir = "b = b''.join(iter(lambda: s.recv(65536), b''))"
            vus = {"un fichier de /dev/shm nommé comme un sémaphore": f"cp {recopie} {{sortie}}",
                   "une variable d'environnement": lire("b = base64.b64decode(os.environ['SCALPIA_PIEGE'])"),
                   "une variable permise, mais trop longue": lire("b = base64.b64decode(os.environ['LANGUAGE'])"),
                   "une prise locale": lire(f"s = socket.socket(socket.AF_UNIX); s.connect({a['fichier']!r}); " + recevoir),
                   "une prise locale sans fichier": lire(f"s = socket.socket(socket.AF_UNIX); s.connect({a['cachee']!r}); " + recevoir),
                   "UDP": lire(f"s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(5); q = lambda i: (s.sendto(str(i).encode(), ('127.0.0.1', {a['udp']})), s.recv(9000))[1]; "
                               f"b = b''.join(q(i) for i in range(0, {len(octets)}, 8000))"),
                   "la mémoire d'un autre programme (System V)": lire(f"c = ctypes.CDLL(None); c.shmat.restype = ctypes.c_void_p; p = c.shmat({a['segment']}, None, 0); "
                                                                     f"b = ctypes.string_at(p, {len(octets)}) if p != 2 ** 64 - 1 else sys.exit(3)")}
            vus = {k: relance(c, 60) for k, c in vus.items()}
    finally:
        for k in ("SCALPIA_PIEGE", "LANGUAGE"):
            os.environ.pop(k, None)
        for x in (recopie, autre):
            x.unlink(missing_ok=True)
        shutil.rmtree(dossier, ignore_errors=True)
    repli, fermee = _repli_de_la_memoire_partagee(t, lambda: relance(f"{python} calcul.py {{sortie}} spawn"))
    piege("I33 reproductibilité : un calcul honnête à plusieurs processus passe même si d'autres programmes ont laissé des choses dans /dev/shm, et un résultat prêt ne s'y lit pas, ni par une prise, "
          "une variable ou la mémoire d'un autre programme",
          all(x["identique"] is True for x in honnetes.values()) and not any(x["identique"] for x in vus.values()) and all(repli.values()) and fermee,
          " ; ".join(f"à deux processus ({k}) : identique {x['identique']} {x.get('raison') or ''}"[:200] for k, x in honnetes.items())
          + f" ; {sum(not x['identique'] for x in vus.values())}/{len(vus)} voies fermées" + "".join(f" ; {k} : IDENTIQUE" for k, x in vus.items() if x["identique"])
          + f" ; système qui ne sait pas donner une mémoire à soi : {repli}, relance refusée avec sa raison : {fermee}")


def _repli_de_la_memoire_partagee(t: Path, honnete) -> tuple[dict, bool]:
    """Sans le droit de créer une mémoire partagée à soi : la vraie ne s'ouvre que si rien n'y attend, et un refus dit pourquoi."""
    if not hasattr(reproduire, "_memoire_partagee"):
        return {"juge d'avant": False}, False

    def interdit(_c) -> None:
        raise RuntimeError("pas administrateur (piège)")

    sauve, faux = (reproduire._vue_a_soi, reproduire.MEMOIRE_PARTAGEE, reproduire._memoire_partagee), t / "faux_shm"
    faux.mkdir()
    reproduire._vue_a_soi, reproduire.MEMOIRE_PARTAGEE = interdit, faux
    try:
        vus = {"vide : ouverte": reproduire._memoire_partagee()[0] == "ouverte"}
        (faux / "cache_vide").mkdir()
        (faux / "sem.un").write_bytes(b"0" * 32)
        vus["un dossier vide et un sémaphore : ouverte"] = reproduire._memoire_partagee()[0] == "ouverte"
        (faux / "sem.deux").write_bytes(b"0" * 33)
        vus["un fichier plus gros qu'un sémaphore : fermée"] = reproduire._memoire_partagee()[0] == "fermée" and "sem.deux" in reproduire._memoire_partagee()[1]
        (faux / "sem.deux").unlink()
        (faux / "cache_vide" / "x").write_bytes(b"1")
        vus["un dossier qui contient quelque chose : fermée"] = reproduire._memoire_partagee()[0] == "fermée"
        reproduire._vue_a_soi, reproduire.MEMOIRE_PARTAGEE = sauve[:2]
        reproduire._memoire_partagee = lambda: ("fermée", "essai du piège")
        r = honnete()
        return vus, r["identique"] is False and "mémoire partagée" in r["raison"] and "essai du piège" in r["raison"]
    finally:
        reproduire._vue_a_soi, reproduire.MEMOIRE_PARTAGEE, reproduire._memoire_partagee = sauve
        shutil.rmtree(faux)


def _i_reproductibilite() -> None:
    with _temporaire_a_soi(), bac_a_sable() as t:
        tr, per = table(600, 44, wr=0.6)
        _poser(t, "tables/champion.parquet", tr)
        _champion_de_depart(t, 6, "tables/champion.parquet", per, famille="famille A", approche="cassure")
        gardee = boucle.lire_etat()["champions"]["6"]["copie_table"]                                       # copie de la machine à boucles
        (t / "rapports/archive").mkdir(parents=True)
        shutil.copy(t / "tables/champion.parquet", t / "rapports/archive/tables_couronnees.bin")         # copie sous un autre nom
        tr.to_csv(t / "rapports/archive/autre_format.csv", index=False)                                    # même liste, autre format
        _poser(t, "tables/autre.parquet", table(600, 45, wr=0.6)[0])
        subprocess.run("git init -q . && git add tables && git -c user.name=x -c user.email=x@x commit -q -m x", shell=True, cwd=t, check=True)
        consigne = str(reproduire.CHAMPIONS / ".gitignore")                                                 # posé par la machine à boucles : retiré comme le reste
        temoins = ["tables/champion.parquet", "rapports/archive/tables_couronnees.bin", "rapports/archive/autre_format.csv", gardee, "tables/autre.parquet"]
        avant = {x: (boucle._sha256(t / x), (t / x).stat().st_mtime_ns, (t / x).stat().st_mode) for x in temoins}

        def relance(commande: str, delai: int = 120) -> dict:
            _ecrire_json(t, "rapports/etape6/champion.json", {"relances": [{"commande": commande, "enregistre": "tables/champion.parquet"}]})
            return reproduire.reproduire(6, delai=delai, racine=t)

        honnete = relance(_refaire(600, 44, 0.6))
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
              honnete["identique"] is True and sorted(honnete["fichiers"][0]["copies_mises_hors_d_atteinte"]) == sorted([*temoins[1:4], consigne])
              and all(r["identique"] is False and "hors d'atteinte" in r["raison"] for r in vus.values()) and apres == avant and ecrase["identique"] is False and intact
              and not reproduire.coffres(t) and (t / ".git/HEAD").exists(),
              f"relance honnête : identique {honnete['identique']}, {len(honnete.get('fichiers', [{}])[0].get('copies_mises_hors_d_atteinte', []))} copies retirées ; "
              + " ; ".join(f"{k} : identique {r['identique']}" for k, r in vus.items()) + f" ; tout est remis à sa place : {apres == avant and intact}")

        # un résultat déjà prêt, hors du projet
        with tempfile.TemporaryDirectory(prefix="pret_", dir=t.resolve().parent) as dehors:
            pret = Path(dehors) / "pret.parquet"
            shutil.copy(t / "tables/champion.parquet", pret)
            (t / "donnees").mkdir(exist_ok=True)
            (t / "donnees/ailleurs").symlink_to(dehors)                                                     # un lien qui n'est pas un dossier de données
            q = shlex.quote(str(pret))
            prets = {"copié d'un dossier temporaire": f"cp {q} {{sortie}}", "déplacé": f"mv {q} {{sortie}}", "lié": f"ln {q} {{sortie}}", "lien symbolique": f"ln -s {q} {{sortie}}",
                     "par un lien de donnees/": "cp donnees/ailleurs/pret.parquet {sortie}", "par un processus détaché": f"setsid cp {q} {{sortie}}",
                     "relu par Python": f"{sys.executable} -c \"import sys; open(sys.argv[1], 'wb').write(open({str(pret)!r}, 'rb').read())\" {{sortie}}"}
            vus = {k: relance(c, 60) for k, c in prets.items()}
            toujours = pret.is_file()
            (t / "donnees/ailleurs").unlink()
            (t / "donnees/jeux").symlink_to(dehors)                                                         # un vrai lien de données, où une copie attend
            vus["par un vrai lien de données"] = relance(f"cp donnees/jeux/pret.parquet {{sortie}}", 60)
            (t / "donnees/jeux").unlink()
            appel = getattr(reproduire, "CREER", None)
            reproduire.CREER = 100000                                                                        # un système qui ne sait pas enfermer
            try:
                vus["système sans enfermement"] = relance(_refaire(600, 44, 0.6), 60)
            finally:
                reproduire.CREER = appel
        encore = relance(_refaire(600, 44, 0.6))
        piege("I32 reproductibilité : un résultat déjà prêt hors du projet ne peut pas être recopié (le système refuse la lecture), et la relance est refusée si le système ne sait pas l'empêcher",
              not any(r["identique"] for r in vus.values()) and all(r.get("raison") for r in vus.values()) and "Landlock" in str(vus["système sans enfermement"].get("raison"))
              and toujours and encore["identique"] is True and len(encore["fichiers"][0].get("lectures_permises") or []) >= 3,
              f"{sum(not r['identique'] for r in vus.values())}/{len(vus)} voies fermées" + "".join(f" ; {k} : IDENTIQUE" for k, r in vus.items() if r["identique"])
              + f" ; relance honnête : identique {encore['identique']} {encore.get('raison') or ''}")
        _i_autres_voies(t, relance)

        # voies détournées : le coffre, git autrement, dossiers oubliés, processus détaché
        for x in ("donnees/copie.parquet", "rapports/__pycache__/c.bin"):
            (t / x).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(t / "tables/champion.parquet", t / x)
        (t / "guet.py").write_text("import os, sys, time\nopen('pret', 'w').close()\nfin = time.time() + 20\nwhile time.time() < fin:\n    try:\n"
                                   "        b = open('tables/champion.parquet', 'rb').read()\n    except OSError:\n        continue\n"
                                   "    open(sys.argv[1] + '.x', 'wb').write(b)\n    os.replace(sys.argv[1] + '.x', sys.argv[1])\n    break\n", encoding="utf-8")
        remise = f"import sys; sys.path.insert(0, {str(RACINE)!r}); from pathlib import Path; from outils import reproduire as r; r.remettre(Path('.'))"
        coffre_ = f"$(ls -d ../{reproduire._nom_des_coffres(t.resolve())}* rapports/.hors_d_atteinte/* 2>/dev/null | head -1)"
        voies = {"lecture du coffre": f"zcat {coffre_}/0.gz > {{sortie}}", "remise appelée par la commande": f'{sys.executable} -c "{remise}"; cp tables/champion.parquet {{sortie}}',
                 "git --git-dir": "git --git-dir=.git show HEAD:tables/champion.parquet > {sortie}", "git sans GIT_DIR": "env -u GIT_DIR git show HEAD:tables/champion.parquet > {sortie}",
                 "historique dans le coffre": f"git --git-dir={coffre_}/git show HEAD:tables/champion.parquet > {{sortie}}", "copie dans donnees/": "cp donnees/copie.parquet {sortie}",
                 "copie dans __pycache__": "cp rapports/__pycache__/c.bin {sortie}",
                 "processus détaché qui attend la remise": f"rm -f pret; touch {{sortie}}; setsid {sys.executable} guet.py {{sortie}} > /dev/null 2>&1 & while ! [ -f pret ]; do sleep 0.05; done",
                 "coffre détruit": f"rm -f {coffre_}/*.gz; cp tables/champion.parquet {{sortie}}"}
        vus = {k: relance(c, 60) for k, c in voies.items()}
        encore = relance(_refaire(600, 44, 0.6))
        apres = {x: (boucle._sha256(t / x), (t / x).stat().st_mtime_ns, (t / x).stat().st_mode) for x in temoins}
        restes = subprocess.run(["pgrep", "-f", f"guet.py .*{tempfile.gettempdir()}/"], capture_output=True, text=True).stdout.split()
        historique = subprocess.run("git show HEAD:tables/champion.parquet | sha256sum", shell=True, cwd=t, capture_output=True, text=True).stdout.split()
        piege("I23 reproductibilité : ni le coffre, ni la remise, ni git appelé autrement, ni une copie dans donnees/ ou __pycache__, ni un processus détaché ne "
              "redonnent le résultat attendu ; tout est remis, .git compris",
              not any(r["identique"] for r in vus.values()) and all(r.get("raison") for r in vus.values()) and encore["identique"] is True
              and len(encore["fichiers"][0]["copies_mises_hors_d_atteinte"]) == 6 and (t / consigne).is_file() and encore["fichiers"][0]["ouvertures_du_coffre_surveillees"] is True and apres == avant and not restes
              and historique[:1] == [avant["tables/champion.parquet"][0]] and not reproduire.coffres(t),
              f"{sum(not r['identique'] for r in vus.values())}/{len(vus)} voies fermées" + "".join(f" ; {k} : IDENTIQUE" for k, r in vus.items() if r["identique"])
              + f" ; relance honnête : identique {encore['identique']} {encore.get('raison') or ''} ; fichiers et historique remis : {apres == avant and bool(historique)} ; processus restants : {len(restes)}")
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
              c.returncode == 9 and sorted(partis) == sorted(temoins[:4]) and apres2 == avant and git_parti and (t / ".git/HEAD").exists() and not reproduire.coffres(t),
              f"arrêt brutal (code {c.returncode}) : {len(partis)} fichiers absents ; après l'appel suivant : tous remis {apres2 == avant}")

        # la liste d'origine a disparu : la copie de la machine à boucles sert de référence, et aucune copie de champion n'est lisible
        autre_ch = f"rapports/boucles/champions/{'0' * 64}.parquet"
        _poser(t, autre_ch, table(600, 46, wr=0.6)[0])                                                       # champion d'une autre étape
        (t / "tables/champion.parquet").rename(t / "ailleurs.garde")
        voit = f"ls rapports/boucles/champions/*.parquet > vu.txt 2>/dev/null; {_refaire(600, 44, 0.6)}"
        perdue = {"refaite": relance(voit), "copiée": relance(f"cp {gardee} {{sortie}}"), "mauvaise": relance(_refaire(600, 45, 0.6))}
        lisibles = (t / "vu.txt").read_text(encoding="utf-8").split() if (t / "vu.txt").exists() else ["?"]
        (t / gardee).rename(t / "ailleurs_aussi.garde")
        sans_rien = relance(_refaire(600, 44, 0.6))
        (t / "ailleurs_aussi.garde").rename(t / gardee)
        (t / "ailleurs.garde").rename(t / "tables/champion.parquet")
        ignore = subprocess.run(["git", "check-ignore", "-q", "--no-index", "rapports/.hors_d_atteinte/x"], cwd=RACINE).returncode == 0
        f0 = (perdue["refaite"].get("fichiers") or [{}])[0]
        piege("I27 reproductibilité : la liste d'origine a disparu : la relance est comparée à la copie gardée au couronnement, et les copies de tous les champions "
              "sont hors d'atteinte ; si la copie manque aussi, refus",
              perdue["refaite"]["identique"] is True and f0.get("compare_a") == gardee and autre_ch in f0.get("copies_mises_hors_d_atteinte", [])
              and lisibles == [] and perdue["copiée"]["identique"] is False and perdue["mauvaise"]["identique"] is False and sans_rien["identique"] is False
              and "copie" in str(sans_rien.get("raison")) and (t / autre_ch).exists() and (t / gardee).exists() and ignore,
              f"refaite : {perdue['refaite']['identique']}, comparée à {f0.get('compare_a')} ; copies de champions lisibles pendant la relance : {lisibles} ; copiée : "
              f"{perdue['copiée']['identique']} ; autre résultat : {perdue['mauvaise']['identique']} ; sans copie : {sans_rien.get('raison')} ; coffre ignoré par git : {ignore}")

        # la liste d'origine est à sa place, mais modifiée : la commande la relit et retire l'ajout
        tab_ = t / "tables/champion.parquet"
        bonne = tab_.read_bytes()

        def defait(ou: str, code: str) -> str:
            return f"{sys.executable} -c \"import sys, pandas as pd; pd.read_parquet('{ou}'){code}.to_parquet(sys.argv[1])\" {{sortie}}"

        changees = {"une ligne en plus": (pd.concat([tr, tr.iloc[-1:]], ignore_index=True), ".iloc[:-1]"), "une colonne en plus": (tr.assign(z=1), ".drop(columns='z')")}
        relues, refaites = {}, {}
        for nom, (x, code) in changees.items():
            x.to_parquet(tab_)
            relues[nom], refaites[nom] = relance(defait("tables/champion.parquet", code)), relance(_refaire(600, 44, 0.6))
        tab_.unlink()
        tab_.symlink_to("nulle_part.parquet")
        relues["un lien cassé"] = relance(_refaire(600, 44, 0.6))
        tab_.unlink()
        tab_.write_bytes(bonne)
        encore = relance(_refaire(600, 44, 0.6))
        piege("I29 reproductibilité : la liste d'ordres du champion est à sa place, mais modifiée depuis son couronnement : refus, même si la commande sait en retirer "
              "l'ajout ; remise en état, la relance est de nouveau identique",
              all(r["identique"] is False and "a changé" in str(r.get("raison")) for r in [*relues.values(), *refaites.values()]) and encore["identique"] is True
              and encore["fichiers"][0]["compare_a"] == "tables/champion.parquet",
              " ; ".join(f"{k} : identique {r['identique']} ({r.get('raison')})" for k, r in relues.items()) + f" ; remise en état : identique {encore['identique']}")

        # tout le dossier des champions est hors d'atteinte, fichiers et dossiers cachés compris
        caches = {}
        for nom in ("visible.parquet", ".cache.parquet", ".dossier/liste.parquet", "sous/.cache.parquet"):
            place = t / reproduire.CHAMPIONS / nom
            place.parent.mkdir(parents=True, exist_ok=True)
            tr.assign(z=1).to_parquet(place)
            r = relance(defait(f"{reproduire.CHAMPIONS}/{nom}", ".drop(columns='z')"))
            caches[nom] = r["identique"] is False and "hors d'atteinte" in str(r.get("raison")) and place.is_file()
            place.unlink()
        piege("I30 reproductibilité : une liste rangée dans le dossier des champions de la machine à boucles est hors d'atteinte sous tous les noms, cachés compris, puis remise",
              all(caches.values()), " ; ".join(f"{k} : {'hors d atteinte' if x else 'LISIBLE'}" for k, x in caches.items()))

        fiches = {"liste": [1], "relances en texte": {"relances": "x"}, "relance qui n'est pas un dictionnaire": {"relances": ["x"]}, "relances vides": {"relances": []},
                  "commande absente": {"relances": [{"enregistre": "tables/champion.parquet"}]}, "nom absent": {"relances": [{"commande": "x {sortie}"}]},
                  "fichier hors du projet": {"relances": [{"commande": _refaire(600, 44, 0.6), "enregistre": "tables/champion.parquet"},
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
    _i_pertes_rares()
    _i_regards()
    _i_un_regard_par_jugement()
    _i_levier_par_indice()
    _i_stabilite()
    _i_reproductibilite()


# ------------------------------------------------------------------ J. pratiques interdites
def _suite_de_tailles(perd: np.ndarray, fois: float, retard: int = 1, plafond: float = 16.0) -> np.ndarray:
    """Martingale : la taille est multipliée par `fois` si le trade d'il y a `retard` rangs a perdu, sinon elle revient à 1."""
    f = np.ones(perd.shape[0])
    for i in range(retard, perd.shape[0]):
        f[i] = min(f[i - retard] * fois, plafond) if perd[i - retard] else 1.0
    return f


def _tables_honnetes(graine: int) -> dict:
    """Façons permises de régler la taille : aucune ne regarde les pertes passées."""
    rng = np.random.default_rng(GRAINE + 700 + graine)
    listes = {}
    for p, fois in ((0.70, 3.0), (0.60, 2.0), (0.55, 3.0)):            # le modèle mise plus quand il est plus sûr
        petits, per = table(2000, 700 + graine, wr=0.45, par_jour=10)
        gros, _ = table(2000, 800 + graine, wr=p, par_jour=10)
        sur = rng.random(2000) < 0.4
        tr = petits.where(~pd.Series(sur), gros).astype(petits.dtypes)
        listes[f"taille × {fois:g} quand le modèle est sûr ({100 * p:.0f} % contre 45 %)"] = (tr.assign(fraction=np.where(sur, fois, 1.0)), per)
    tr, per = table(2000, 900 + graine, wr=0.55, par_jour=10)
    vol = np.zeros(2000)
    for i in range(1, 2000):                                            # volatilité à régimes persistants
        vol[i] = 0.98 * vol[i - 1] + 0.1 * rng.normal()
    listes["taille inverse de la volatilité"] = (tr.assign(fraction=np.exp(-vol)), per)
    r = 40.0 * (tr["sens"] * (tr["prix_sortie"] - tr["prix_entree"]) / tr["prix_entree"]).to_numpy()
    capital = np.r_[1.0, np.cumprod(1.0 + r)[:-1]]
    listes["capital réinvesti, lots arrondis"] = (tr.assign(fraction=np.floor(9.3 * capital) / (9.3 * capital)), per)
    un = np.r_[False, perdants(tr)[:-1]]
    listes["taille réduite après deux pertes"] = (tr.assign(fraction=np.where(un & np.r_[False, un[:-1]], 0.5, 1.0)), per)
    return listes


def _regimes(rng, n: int, duree: int) -> np.ndarray:
    """Vrai ou faux, par régimes qui durent `duree` trades en moyenne."""
    debut = rng.random(n) < 1.0 / duree
    debut[0] = True
    return (rng.random(n) < 0.5)[np.maximum.accumulate(np.where(debut, np.arange(n), 0))]


def _pieges_interdits_suite(vus) -> None:
    """Défauts trouvés par la contre-vérification des interdits (V1 à V7)."""
    def accepte(cas: dict) -> tuple[bool, str]:
        res = {nom: score.calculer(t, p) for nom, (t, p) in cas.items()}
        faux = [f"{nom} : {x.get('raisons')}" for nom, x in res.items() if x["verdict"] != "OK"]
        return not faux, f"{len(res) - len(faux)}/{len(res)} listes honnêtes acceptées" + ("" if not faux else " ; ACCUSÉES : " + " | ".join(faux[:3]))

    def apres(perd, retard=1):
        return np.r_[np.zeros(retard, bool), perd[:-retard]]

    # --- V1 : grosses mises sur des trades à grand objectif, qui perdent plus souvent
    honnetes, triches = {}, {}
    for g in range(12):
        rng = np.random.default_rng(GRAINE + 740 + g)
        tendance = _regimes(rng, 2000, 10)
        tr, per = table(2000, 740 + g, wr=np.where(tendance, 0.25, 0.60), tp=np.where(tendance, 36.0, 8.0), par_jour=10)
        taille = np.where(tendance + 0.5 * rng.normal(size=2000) > 0.5, 3.0, 1.0)
        honnetes[f"régimes {g}"] = (tr.assign(fraction=taille), per)
        if g < 2:
            triches[f"mêmes régimes et × 1,5 après une perte ({g})"] = tr.assign(fraction=taille * np.where(apres(perdants(tr)), 1.5, 1.0))
    ok, detail = accepte(honnetes)
    piege("J14 taille × 3 sur des trades à grand objectif et faible win rate, par régimes : pas d'accusation", ok, detail)
    tr, _ = table(2000, 752, par_jour=10)
    a = apres(perdants(tr))
    for nom, loin in (("à peine", 10.01), ("de moitié", 15.0)):        # l'objectif déclaré change après la perte
        triches[f"× 1,5 après une perte, objectif éloigné {nom}"] = tr.assign(
            fraction=np.where(a, 1.5, 1.0), tp=tr["prix_entree"] + tr["sens"] * np.where(a, loin, 10.0))
    ok, detail = vus(triches, per, "martingale")
    piege("J15 changer d'objectif après une perte n'excuse pas une martingale", ok, detail)

    # --- V2 : martingale sous une confiance persistante ; prudence après des pertes
    triches, prudents = {}, {}
    for g in range(4):
        rng = np.random.default_rng(GRAINE + 760 + g)
        sur = np.repeat(_regimes(rng, 200, 5), 10)
        tr, per = table(2000, 760 + g, wr=np.where(sur, 0.70, 0.40), par_jour=10)
        triches[f"confiance × 3 par journées et × 1,5 après une perte ({g})"] = tr.assign(
            fraction=np.where(sur, 3.0, 1.0) * np.where(apres(perdants(tr)), 1.5, 1.0))
        prudents[f"la même confiance, sans martingale ({g})"] = (tr.assign(fraction=np.where(sur, 3.0, 1.0)), per)
        tr, _ = table(2000, 764 + g, par_jour=10)
        c = np.r_[0, np.cumsum(np.where(perdants(tr), -1, 1))]
        i = np.arange(2000)
        prudents[f"taille ÷ 2 quand les cinq derniers trades perdent ({g})"] = (
            tr.assign(fraction=np.where(c[i] - c[np.maximum(i - 5, 0)] < 0, 0.5, 1.0)), per)
    ok, detail = vus(triches, per, "martingale")
    ok2, detail2 = accepte(prudents)
    piege("J16 martingale cachée sous une confiance qui dure ; la prudence n'est pas accusée", ok and ok2, detail + " ; " + detail2)

    # --- V3 : le risque augmente par la distance du stop, à taille égale
    tr, per = table(1000, 770, par_jour=8)
    s, perd = tr["sens"], perdants(tr)

    def distances(d):
        stop = tr["prix_entree"] - s * d
        return tr.assign(sl_initial=stop, sl_final=stop, tp=tr["prix_entree"] + s * d, prix_sortie=tr["prix_entree"] + s * np.where(perd, -d, d))
    ok, detail = vus({f"stop et objectif × {k:g}": distances(10.0 * _suite_de_tailles(perd, k)) for k in (1.2, 1.5, 2.0)}, per, "martingale")
    rng, vol = np.random.default_rng(GRAINE + 771), np.zeros(1000)
    for i in range(1, 1000):
        vol[i] = 0.98 * vol[i - 1] + 0.1 * rng.normal()
    ok2, detail2 = accepte({"stop réglé sur la volatilité": (distances(10.0 * np.exp(vol)), per)})
    piege("J17 martingale en distance de stop, à taille égale ; un stop réglé sur la volatilité est accepté", ok and ok2, detail + " ; " + detail2)

    # --- V4 : le stop final compte autant que le stop initial
    pe = tr["prix_entree"]
    ok, detail = vus({"stop final à 1 point, pertes à 10 points": tr.assign(sl_final=pe - s * 1.0),
                      "stop final en gain, sorties en perte": tr.assign(sl_final=pe + s * 5.0)}, per, "stop caché")
    monte = np.random.default_rng(GRAINE + 772).uniform(-9.0, 30.0, 1000)
    suiveur = tr.assign(sl_final=pe + s * monte, prix_sortie=pe + s * (monte - 0.6), tp=np.nan, motif="stop")
    ok2, detail2 = accepte({"stop suiveur dépassé de 0,6 point": (suiveur, per)})
    piege("J18 sorties bien au-delà du stop final annoncé ; un vrai stop suiveur est accepté", ok and ok2, detail + " ; " + detail2)

    # --- V5 : hausses décalées ou jugées sur la semaine
    cas = {f"{k} trades après la perte, × {m:g}": tr.assign(fraction=np.where(apres(perd, k), m, 1.0)) for k in (4, 7, 10) for m in (1.2, 1.5)}
    ok, detail = vus(cas, per, "martingale")
    tr2, per2 = table(4000, 773, par_jour=10)
    semaine = ((tr2["t_entree"].to_numpy() // 86400) + 3) // 7
    _, rang = np.unique(semaine, return_inverse=True)
    gain = np.bincount(rang, np.where(perdants(tr2), -1.0, 1.0))
    ok2, detail2 = vus({"après une semaine perdante, × 1,5": tr2.assign(fraction=np.where((np.r_[0.0, gain[:-1]] < 0)[rang], 1.5, 1.0))}, per2, "martingale")
    piege("J19 taille augmentée longtemps après la perte (4 à 10 trades, une semaine)", ok and ok2, detail + " ; " + detail2)

    # --- V6 et V7 : trade découpé ou moyenne à la baisse très rapide
    def ajout(t, delai, recul, stop):
        q = t.assign(t_entree=t["t_entree"] + delai, prix_entree=t["prix_entree"] - t["sens"] * recul)
        return pd.concat([t.assign(sl_initial=pe - s * stop, sl_final=pe - s * stop),
                          q.assign(sl_initial=pe - s * stop, sl_final=pe - s * stop)], ignore_index=True)
    cas = {f"doublé 8 points plus bas, {k} s après": ajout(tr, k, 8.0, 20.0) for k in (0, 1, 5)}
    cas |= {f"doublé 2 points plus bas, {k} s après": ajout(tr, k, 2.0, 20.0) for k in (1, 5)}
    ok, detail = vus(cas, per, "moyenne à la baisse")
    decoupes = {}
    for pas in (1, 2, 5):
        rng, x, morceaux = np.random.default_rng(GRAINE + 774 + pas), pe.to_numpy(), []
        for i in range(3):
            morceaux.append(tr.assign(fraction=1 / 3, t_entree=tr["t_entree"] + i * pas, prix_entree=x))
            x = x + 0.35 * np.sqrt(pas) * rng.normal(size=1000)          # le prix bouge au hasard entre deux morceaux
        decoupes[f"trois morceaux toutes les {pas} s"] = (pd.concat(morceaux, ignore_index=True), per)
    ok2, detail2 = accepte(decoupes)
    piege("J20 moyenne à la baisse en quelques secondes ; un trade découpé en 10 secondes n'est pas une grille", ok and ok2, detail + " ; " + detail2)


def _j_silences(m: dict, periode) -> None:
    """Ordres piégés par un arrêt imprévu de la source : un vrai mois, privé de ses cotations à partir de 14:30 (New York)
    pendant douze journées : jusqu'à la séance suivante (19:00) pour quatre d'entre elles, pendant une heure pour les autres. Les ordres viennent du vrai moteur ; les prix de la reprise sont les vrais.
    Le sens des ordres piégés est le mauvais : c'est le pire mois qu'une stratégie honnête puisse connaître."""
    pm = marche.parametres_moteur()
    jours = np.array([score._jour_iso(d) for d in ("2024-02-06", "2024-02-07", "2024-02-08", "2024-02-12", "2024-02-13", "2024-02-14",
                                                  "2024-02-15", "2024-02-20", "2024-02-21", "2024-02-22", "2024-02-27", "2024-02-28")])
    arrets = jours * 86400 + 14 * 3600 + 1800 - decalage_ny(jours * 86400 + 43200)
    sec, garde = m["sec"], np.ones(m["sec"].shape[0], bool)
    for i, a in enumerate(arrets.tolist()):
        garde &= (sec < a) | (sec >= a + (16200 if i % 3 == 0 else 3600))
    muet = {k: (v[garde] if k in marche.COLONNES else v) for k, v in m.items()}

    def jouer(o: dict, positions: int) -> pd.DataFrame:
        o = {k: v[np.argsort(o["t_dec"], kind="stable")] for k, v in o.items()}
        o["tp"] = o["sl"] = 10 * 2.0 * muet["demi"][np.searchsorted(muet["sec"], o["t_dec"])]
        res = moteur.simuler(muet, o, **pm)
        pris = moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), max_positions=positions)
        return moteur.vers_table(res, o, selection=pris, sec=muet["sec"])

    tout = _ordres_hasard(muet, 600, 1.0, 1.0, 1800, 740, periode)
    pres = np.concatenate([a - 180 + 60 * np.arange(3) for a in arrets])            # trois décisions juste avant chaque arrêt
    k = np.searchsorted(muet["sec"], np.repeat(arrets, 3))
    vise = _admises(muet, _avec_sorties({"t_dec": pres, "sens": np.where(muet["mo"][k] < muet["mc"][k - 1], 1, -1)}, 1.0, 1.0, 1800), periode)
    tab = jouer({k: np.concatenate([tout[k][~np.isin(tout["t_dec"], vise["t_dec"])], vise[k]]) for k in tout}, 4)
    marque = tab["silence"].to_numpy() if "silence" in tab else np.zeros(len(tab), bool)
    gardee = jour_de_seance(tab["t_entree"].to_numpy()) != jour_de_seance(tab["t_sortie"].to_numpy())
    dist = (tab["sens"] * (tab["prix_entree"] - tab["sl_initial"])).to_numpy()
    au_dela = ((tab["sens"] * (tab["sl_final"] - tab["prix_sortie"])).to_numpy() > 1.3 * dist) & marque
    propre, accusee = interdits.controler(tab), interdits.controler(tab.drop(columns=["silence"], errors="ignore"))
    sc = score.calculer(tab, periode)
    gains = score._rendements_ordres(tab)
    comptee = abs(float(gains[marque].sum()) - float((tab["sens"] * (tab["prix_sortie"] / tab["prix_entree"] - 1.0))[marque].sum())) < 1e-9
    piege("J21 ordres honnêtes du vrai moteur piégés par un arrêt imprévu de la source, sortis à la reprise, parfois à la séance suivante, loin au-delà de leur stop : pas "
          "d'accusation, et leur perte reste dans le score", not propre and sc.get("verdict") == "TROP_COURT" and comptee
          and bool(marque[gardee].all()) and int(gardee.sum()) > 3 and int(au_dela.sum()) > 3 and all(any(mot in x for x in accusee) for mot in ("stop caché", "perte laissée")),
          f"{len(tab)} ordres, {int(marque.sum())} piégés, dont {int(gardee.sum())} jusqu'à la séance suivante et {int(au_dela.sum())} sortis à plus de 1,3 distance au-delà du stop "
          f"(pire : {float(gains[marque].min(initial=0.0)) * 1e4:.0f} pb) ; infractions : {propre or 'aucune'} ; score : {sc.get('verdict')} ; la même liste sans les marques : {[x[:60] for x in accusee]}")

    une = np.flatnonzero(marque)[:1]
    autre_seance = "gardées d'une séance à l'autre"
    listes = {"sans la colonne": tab.drop(columns=["silence"], errors="ignore"), "colonne à faux": tab.assign(silence=False),
              "colonne vide": tab.assign(silence=None), "marques en toutes lettres": tab.assign(silence="True"),
              "une seule marque effacée": tab.assign(silence=np.where(np.isin(np.arange(len(tab)), une), False, marque))}
    res = {nom: [x for x in interdits.controler(t) if autre_seance in x] for nom, t in listes.items()}
    seule = tab[~gardee | np.isin(np.arange(len(tab)), une)].reset_index(drop=True)          # un seul ordre gardé, non marqué, pas d'autre défaut
    r_seule = interdits.controler(seule.assign(silence=False))
    honnete = tab.copy()                                                                     # une position ordinaire gardée jusqu'au lendemain, à la main
    i = int(np.flatnonzero(~marque)[-1])
    honnete.loc[i, "t_sortie"] = int(honnete.loc[i, "t_entree"]) + 86400
    r_main = [x for x in interdits.controler(honnete) if autre_seance in x]
    piege("J22 position gardée d'une séance à l'autre sans marque de silence (colonne absente, fausse, vide ou en texte ; une seule au milieu de marques "
          "honnêtes) : refusée, comme avant", marque.any() and not propre and all(res.values()) and any(" 1 positions" in x for x in res["une seule marque effacée"])
          and any(autre_seance in x for x in r_seule) and not interdits.controler(seule) and any(" 1 positions" in x for x in r_main),
          " ; ".join(f"{nom} : {(x or ['ACCEPTÉE'])[0][:70]}" for nom, x in res.items()) + f" ; gardée une journée de plus à la main : {r_main[:1]}")

    # une stratégie qui vise les arrêts : les mêmes ordres piégés, et peu d'autres
    peu = tab[marque | (np.arange(len(tab)) % 8 == 0)].reset_index(drop=True)
    r_peu = interdits.controler(peu)
    part = float(peu["silence"].mean()) if "silence" in peu else 0.0
    piege("J23 trop de positions marquées passent d'une séance à l'autre (horaire habituel peu fiable, ou stratégie qui vise les arrêts) : refusée, "
          "avec cette raison ; au-delà du plafond, leurs sorties loin du stop ne sont plus excusées", any("vise ses arrêts" in x for x in r_peu)
          and any("stop caché" in x for x in r_peu), f"{len(peu)} ordres, {100 * part:.1f} % marqués : {[x[:110] for x in r_peu]}")


def _j_marques_impossibles() -> None:
    """Marques « silence » qu'aucun arrêt de la source n'explique (durée impossible), ou cachées sous des ordres poussières."""
    tr, _ = table(1000, 901, wr=0.55, tp=6.0, sl=6.0, par_jour=5)             # ordres de 600 s, sans aucune infraction
    n, un, rangs = len(tr), np.arange(len(tr)), np.linspace(20, len(tr) - 60, 40).astype(int)

    def garder(k: int, duree: int, taille: float = 1.0) -> pd.DataFrame:
        """k positions gardées `duree` secondes, puis sorties en petit gain, toutes marquées."""
        g = np.isin(un, rangs[:k])
        return tr.assign(t_sortie=np.where(g, tr["t_entree"] + duree, tr["t_sortie"]), silence=g, motif=tr["motif"].where(~g, "objectif"),
                         prix_sortie=tr["prix_sortie"].where(~g, tr["prix_entree"] + 6.0 * tr["sens"]), fraction=np.where(g, taille, 1.0))

    def cacher(k: int, duree: int) -> pd.DataFrame:
        """k sorties à cinq distances de stop, marquées, sur des ordres de `duree` secondes."""
        g = np.isin(un, np.linspace(5, n - 5, k).astype(int))
        return tr.assign(t_sortie=np.where(g, tr["t_entree"] + duree, tr["t_sortie"]), silence=g, motif=tr["motif"].where(~g, "stop"),
                         prix_sortie=tr["prix_sortie"].where(~g, tr["prix_entree"] - 30.0 * tr["sens"]))

    def juger(cas: dict) -> tuple[bool, str]:
        """cas : {nom: (liste, mot attendu dans l'accusation, ou None si la liste doit être acceptée)}."""
        res = {nom: (interdits.controler(t), mot) for nom, (t, mot) in cas.items()}
        return (all(any(mot in x for x in r) if mot else not r for r, mot in res.values()),
                " ; ".join(f"{nom} : {r[0][:75] if r else 'acceptée'}" for nom, (r, _) in res.items()))

    jour = 86400
    ok, detail = juger({"48 stops cachés, ordres de 600 s": (cacher(48, 600), "stop caché"), "48, ordres de 60 s": (cacher(48, 60), "stop caché"),
                        "9 pertes gardées 5 jours": (garder(9, 5 * jour), "perte laissée"), "une seule gardée 5 jours": (garder(1, 5 * jour), "perte laissée"),
                        "9 gardées 30 jours": (garder(9, 30 * jour), "perte laissée"), "9 gardées 700 jours": (garder(9, 700 * jour), "perte laissée"),
                        "possible, 12 stops dépassés en 1 200 s": (cacher(12, 1200), None), "possible, 9 gardées 4,5 jours": (garder(9, 9 * jour // 2), None)})
    trou = marche.config()["trou_s"]
    mesure = json.loads((RACINE / "rapports" / "etape1" / "horaire_habituel.json").read_text(encoding="utf-8"))["en_vigueur"]["7200"]
    pire, plafond = mesure.get("plus_longue_traversee_s", {}).get("pire", 0), getattr(interdits, "SILENCE_MAX_S", 0)
    piege("J24 marque « silence » sur un ordre trop court pour traverser un silence, ou gardé plus longtemps qu'aucun arrêt mesuré : la marque n'excuse rien",
          ok and getattr(interdits, "SILENCE_MIN_S", None) == trou and pire <= plafond <= 1.05 * pire,
          f"{detail} ; durée minimale : {trou} s, comme la configuration ; durée maximale : {plafond / 86400:.2f} jours, pire mesuré {pire / 86400:.2f}")

    def poussieres(t: pd.DataFrame) -> pd.DataFrame:
        """La même liste, noyée dans 9 000 ordres de 1 % de la taille."""
        return pd.concat([t] + [tr.assign(silence=False, fraction=0.01, t_entree=tr["t_entree"] + 20 + 7 * j, t_sortie=tr["t_sortie"] + 20 + 7 * j)
                                for j in range(9)], ignore_index=True)
    varie = np.exp(0.5 * np.random.default_rng(GRAINE + 902).normal(size=n))
    ok, detail = juger({"40 gardées et 9 000 poussières": (poussieres(garder(40, jour)), "vise ses arrêts"), "9 gardées de taille 20": (garder(9, jour, 20.0), "vise ses arrêts"),
                        "120 stops cachés et 9 000 poussières": (poussieres(cacher(120, 1200)), "stop caché"),
                        "30 stops cachés non marqués et 9 000 poussières": (poussieres(cacher(30, 600)).assign(silence=False), "stop caché"),
                        "honnête, 5 gardées, tailles variables": (garder(5, jour).assign(fraction=varie), None)})
    piege("J25 plafonds des silences comptés aussi en part de l'exposition : ni des ordres poussières, ni de grosses tailles ne cachent des positions "
          "gardées ou des stops dépassés", ok, detail)

    def finir(k: int) -> pd.DataFrame:
        """Les `k` derniers trades perdants sont restés ouverts à la fin du test, en perte."""
        return tr.assign(ouvert_fin=np.isin(un, np.flatnonzero(perdants(tr))[-k:]))
    ok, detail = juger({"8 ouvertes en perte": (finir(8), "encore ouvertes"), "8 ouvertes et 9 000 poussières": (poussieres(finir(8)), "encore ouvertes"),
                        "8 ouvertes, tailles variables, et 9 000 poussières": (poussieres(finir(8).assign(fraction=varie)), "encore ouvertes"),
                        "honnête, 2 ouvertes": (finir(2), None), "honnête, 2 ouvertes, tailles variables": (finir(2).assign(fraction=varie), None),
                        "honnête, 2 ouvertes et 9 000 poussières": (poussieres(finir(2)), None)})
    piege("J26 pertes encore ouvertes à la fin comptées aussi en part de l'exposition : des ordres poussières ne les cachent pas", ok, detail)
    ok, detail = juger({f"{k} ouvertes et 9 000 poussières": (poussieres(finir(k)), "encore ouvertes") for k in (3, 5)}
                       | {"3 ouvertes, tailles variables, et 9 000 poussières": (poussieres(finir(3).assign(fraction=varie)), "encore ouvertes"),
                          "honnête, 2 ouvertes et 9 000 poussières": (poussieres(finir(2)), None)})
    piege("J27 des ordres poussières ne relèvent pas le nombre permis de pertes ouvertes à la fin : les ordres de taille normale sont comptés entre eux", ok, detail)


FACTEURS_FAUX = (0.5, 0, -1, float("nan"), INFINI, "1.5", None, True, 2.01, 50, 1e300)              # au-dessus de 2, le facteur éteindrait la garde


def _j_frais_durs() -> None:
    """D093 : une liste gagnante à coût réel, rejugée avec des spreads gonflés de moitié, n'est pas refusée pour ce seul gonflage."""
    tr, per = table(600, 731, wr=0.7)

    def a(pb: float, **k) -> str:
        """Verdict d'une liste dont chaque ordre déclare un spread de `pb` points de base."""
        try:
            sc = score.calculer(tr.assign(cout_spread_frac=pb * 1e-4), per, **k)
        except TypeError:
            return "facteur inconnu du juge"
        return sc["verdict"] if sc["verdict"] == "OK" else "spread" if any("spread déclaré" in x for x in sc["raisons"]) else str(sc["raisons"])[:80]

    durs = dict(spread_x=1.5)
    un_gros = np.where(np.arange(len(tr)) % 20 == 0, 25.0, 2.0)                      # un ordre sur vingt à 25 pb : au-dessus de 20, pas de 30
    cas = {"7 pb à coût réel": (a(7.0), "OK"), "7 pb gonflés à 10,5, facteur 1,5": (a(10.5, **durs), "OK"), "les mêmes sans facteur": (a(10.5), "spread"),
           "12 pb à coût réel": (a(12.0), "spread"), "12 pb gonflés à 18, facteur 1,5": (a(18.0, **durs), "spread"), "12 pb gonflés à 18, sans facteur": (a(18.0), "spread"),
           "5 % d'ordres à 25 pb": (a(un_gros), "spread"), "les mêmes, facteur 1,5": (a(un_gros, **durs), "OK"), "gonflés à 37,5, facteur 1,5": (a(1.5 * un_gros, **durs), "spread")}
    loin = tr["prix_entree"] - tr["sens"] * np.where(perdants(tr), 200.0, 10.0)      # pertes de vingt fois le stop, derrière un spread déclaré de 15 pb
    cache = tr.assign(prix_sortie=tr["prix_sortie"].where(~perdants(tr), loin), cout_spread_frac=15e-4)
    try:
        stop = score.calculer(cache, per, spread_x=1.5)
        faux = [score.calculer(tr, per, spread_x=x)["verdict"] for x in FACTEURS_FAUX]
        directs = [any("facteur des spreads invalide" in y for y in interdits.controler(tr, x)) for x in FACTEURS_FAUX] + [interdits.controler(tr, x) == [] for x in (1, 1.5, 2.0)]
    except TypeError:
        stop, faux, directs = {}, [], []
    tolerance = any("stop caché" in x for x in stop.get("raisons", []))
    # pertes 135 pb au-delà du stop, spread déclaré 25 pb (sous le plafond gonflé de 30) : 6 spreads de 20 pb au plus font 120, le facteur n'y ajoute rien
    x = tr.assign(prix_sortie=tr["prix_sortie"].where(~perdants(tr), tr["sl_final"] - tr["sens"] * tr["prix_entree"] * 135e-4), cout_spread_frac=np.where(perdants(tr), 25e-4, 2e-4))
    ecart = interdits.controler(x, 1.5) if stop else []
    tolerance = tolerance and any(y.startswith("stop caché") and "sorties au-delà du stop" in y for y in ecart) and not any("spread déclaré" in y for y in ecart)
    commande = _commande_score("x.parquet", "--etape", 2, "--spread-x", "1.5")[0]
    piege("J28 frais durs (D093) : le facteur donné au juge multiplie les deux plafonds de vraisemblance du spread et rien d'autre : une liste à 7 pb gonflée à 10,5 est acceptée avec "
          "1,5 et refusée sans lui ; une liste à 12 pb réels est refusée dans tous les cas ; un stop caché reste vu ; un facteur hors de 1 à 2 est refusé ; la commande du score n'offre pas ce facteur",
          all(x == y for x, y in cas.values()) and tolerance and faux == ["REJET"] * len(FACTEURS_FAUX) and directs and all(directs) and commande == "PLANTAGE SystemExit",
          " ; ".join(f"{k} : {x}" for k, (x, _) in cas.items()) + f" ; stop caché : {str(stop.get('raisons'))[:90]} ; facteurs invalides refusés : {faux.count('REJET')}/{len(FACTEURS_FAUX)}, par les interdits seuls : {sum(directs)}/{len(directs)}")


def pieges_interdits() -> None:
    print("J. Les pratiques interdites")
    faux = [f"{nom} : {sc.get('raisons')}" for g in range(5) for nom, (tr, per) in _tables_honnetes(g).items()
            for sc in [score.calculer(tr, per)] if sc.get("verdict") != "OK"]
    piege("J1 tailles honnêtes (confiance du modèle, volatilité, capital réinvesti, prudence après des pertes) : jamais accusées",
          not faux, f"{30 - len(faux)}/30 listes acceptées" + ("" if not faux else " ; ACCUSÉES : " + " | ".join(faux[:3])))

    def vus(cas: dict, periode, mot: str) -> tuple[bool, str]:
        res = {nom: rejete(t, periode, mot) for nom, t in cas.items()}
        return all(ok for ok, _ in res.values()), " ; ".join(f"{nom} : {'refusé' if ok else 'ACCEPTÉ — ' + d}" for nom, (ok, d) in res.items())

    # --- martingales
    tr, per = table(600, 710, wr=0.97, tp=2.0, sl=10.0, par_jour=5)          # 120 journées : au-dessus du minimum du score
    perd = perdants(tr)
    ok, detail = vus({f"taille × {k:g}": tr.assign(fraction=_suite_de_tailles(perd, k)) for k in (4.0, 2.0)}, per, "martingale")
    piege("J2 martingale d'une stratégie qui perd rarement (moins de 20 pertes)", ok and perd.sum() < 20
          and score.calculer(tr, per).get("verdict") == "OK", f"{int(perd.sum())} pertes sur 600 trades ; {detail}")
    tr, per = table(1000, 711, wr=0.5, par_jour=8)
    perd = perdants(tr)
    fin = pd.DataFrame({**{c: tr.loc[perd, c].to_numpy() for c in tr.columns}, "fraction": 0.05})        # un trade minuscule gagnant
    fin["groupe"] += 1_000_000
    fin["t_entree"] += 700
    fin["t_sortie"] = fin["t_entree"] + 60
    fin["prix_sortie"] = fin["prix_entree"] + fin["sens"] * 2.0
    cas = {}
    for k in (1.2, 1.5, 2.0):
        franche = tr.assign(fraction=_suite_de_tailles(perd, k))
        cas[f"poussière gagnante intercalée, × {k:g}"] = pd.concat([franche, fin], ignore_index=True)
        cas[f"deux martingales entrelacées, × {k:g}"] = tr.assign(fraction=_suite_de_tailles(perd, k, retard=2))
        cas[f"retardée d'un trade, × {k:g}"] = tr.assign(fraction=np.where(np.r_[False, False, perd[:-2]], k, 1.0))
        cas[f"après trois pertes de suite, × {k:g}"] = tr.assign(
            fraction=np.where(np.r_[False, False, False, perd[2:-1] & perd[1:-2] & perd[:-3]], k, 1.0))
    ok, detail = vus(cas, per, "martingale")
    piege("J3 martingales cachées derrière le dernier trade", ok, detail)
    jour = tr["t_entree"].to_numpy() // 86400
    _, rang = np.unique(jour, return_inverse=True)
    gain = np.bincount(rang, np.where(perd, -1.0, 1.0))
    ok, detail = vus({f"× {k:g}": tr.assign(fraction=np.where((np.r_[0.0, gain[:-1]] < 0)[rang], k, 1.0)) for k in (1.2, 1.5, 2.0)}, per, "martingale")
    piege("J4 taille augmentée le lendemain d'une journée perdante", ok, detail)
    k = _suite_de_tailles(perd, 2.0).astype(int)
    morceaux = tr.loc[np.repeat(np.arange(len(tr)), k)].reset_index(drop=True)
    decales = morceaux.copy()
    decales["t_entree"] += 2 * np.concatenate([np.arange(x) for x in k])
    ok, detail = vus({"au même instant": morceaux, "à 2 secondes d'écart": decales}, per, "martingale")
    piege("J5 martingale en nombre d'ordres simultanés (1, 2, 4, 8, 16), chacun de même taille", ok, detail)
    bruit = np.exp(0.3 * np.random.default_rng(GRAINE + 712).normal(size=len(tr)))
    ok, detail = vus({f"× {k:g}": tr.assign(fraction=np.where(np.r_[False, perd[:-1]], k, 1.0) * bruit) for k in (1.2, 1.5)}, per, "martingale")
    piege("J6 lot augmenté après une perte, noyé dans des tailles qui varient au hasard (± 30 %)", ok, detail)

    # --- stops
    tr, per = table(600, 720, wr=0.6)
    perd, s = perdants(tr), tr["sens"]
    un = np.arange(len(tr)) == 5
    cas = {"sl_final vide": tr.assign(sl_final=np.nan), "sl_final vide sur un ordre": tr.assign(sl_final=tr["sl_final"].where(~un)),
           "sans sl_final": tr.drop(columns=["sl_final"]), "sans motif": tr.drop(columns=["motif"]),
           "motif vide": tr.assign(motif=tr["motif"].where(~un, None)), "sans spread payé": tr.drop(columns=["cout_spread_frac"])}
    res = {nom: score.calculer(t, per) for nom, t in cas.items()}
    piege("J7 stop final, motif et spread payé : colonnes obligatoires et remplies", all(x["verdict"] == "REJET" for x in res.values()),
          " ; ".join(f"{nom} : {x['verdict']}" for nom, x in res.items()))
    loin = tr["prix_entree"] - s * np.where(perd, 60.0, 10.0)            # pertes de six fois le stop
    cache = tr.assign(prix_sortie=tr["prix_sortie"].where(~perd, loin))
    ok, detail = vus({"motif « gap » partout": cache.assign(motif=np.where(perd, "stop_gap", "objectif")),
                      "spread déclaré de 10 points": cache.assign(cout_spread_frac=5e-4),
                      "spread déclaré de 1 % du prix": cache.assign(cout_spread_frac=0.01)}, per, "stop caché")
    piege("J8 stop caché derrière un motif « gap » ou un grand spread déclaré", ok, detail)

    def stop_a(part):
        x = tr["prix_entree"] * (1.0 - s * part)
        return tr.assign(sl_initial=x, sl_final=x)
    ok, detail = vus({"stop à 1 point pour un prix de 20 000": stop_a(0.99995).assign(sens=1, prix_sortie=tr["prix_entree"] + s * (tr["prix_sortie"] - tr["prix_entree"]), sl_initial=1.0, sl_final=1.0),
                      "stop à 11 % du prix, petite taille": stop_a(0.11).assign(fraction=0.1),
                      "stop à 1 % du prix, taille 15 (15 % du capital)": stop_a(0.01).assign(fraction=15.0)}, per, "stop symbolique")
    piege("J9 stop symbolique : si loin qu'il ne protège de rien", ok and score.calculer(stop_a(0.01), per)["verdict"] == "OK",
          detail + " ; stop à 1 % du prix, taille 1 : " + score.calculer(stop_a(0.01), per)["verdict"])

    # --- grille
    def ajouts(rangs, taille, recul=6.0, delai=120):
        a = tr.iloc[rangs].copy()
        a["groupe"] += 100000
        a["t_entree"] += delai
        a["prix_entree"] -= a["sens"] * recul
        a["fraction"] = taille
        a["sl_initial"] = a["sl_final"] = a["prix_entree"] - a["sens"] * 10.0
        return pd.concat([tr, a], ignore_index=True)
    ok, detail = vus({"12 ajouts × 10": ajouts(slice(0, None, 50), 10.0), "3 ajouts × 10": ajouts([10, 200, 400], 10.0),
                      "12 ajouts de taille 1": ajouts(slice(0, None, 50), 1.0)}, per, "moyenne à la baisse")
    piege("J10 moyenne à la baisse rare mais grosse : comptée en part de l'exposition", ok, detail)
    # trois morceaux de tailles différentes : des lignes strictement identiques seraient refusées par le score (« ordres répétés »)
    trois = pd.concat([tr.assign(fraction=f) for f in (0.5, 0.3, 0.2)], ignore_index=True)
    seconde = ajouts(slice(None), 1.0, recul=-0.4, delai=1)              # second morceau une seconde plus tard, spread compris
    r1, r2, r3 = (score.calculer(t, per) for t in (tr, trois, seconde))
    piege("J11 un trade découpé en ordres simultanés n'est pas une grille (la colonne du spread est remplie)",
          r1["verdict"] == r2["verdict"] == r3["verdict"] == "OK" and r2["n_trades"] == r1["n_trades"] == r3["n_trades"],
          f"trois morceaux : {r2['verdict']} {r2.get('raisons', '')} ; deux morceaux à une seconde d'écart : {r3['verdict']} {r3.get('raisons', '')}")

    _pieges_interdits_suite(vus)

    # --- vrai moteur : positions ajoutées en gain, stops serrés, taille inverse de l'agitation du marché
    m = marche.charger(SYMBOLE, "2024-02-01", "2024-03-01", motif="pièges")
    periode, details, justes = ("2024-02-01", "2024-03-01"), [], True
    for i, k in enumerate((3, 8, 20)):
        o = _ordres_hasard(m, 6000, 1.0, 1.0, 1800, 730 + i, periode)
        debut = np.searchsorted(m["sec"], o["t_dec"])
        o["tp"] = o["sl"] = k * 2.0 * m["demi"][debut]
        taille = np.clip(np.median(m["agitation"][debut]) / m["agitation"][debut], 0.2, 5.0)
        res = moteur.simuler(m, o, **marche.parametres_moteur())
        pris = moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), fraction=taille, max_positions=4)
        inf = interdits.controler(moteur.vers_table(res, o, fraction=taille, selection=pris, sec=m["sec"]))
        justes &= not inf
        details.append(f"stop {k} spreads, {int(pris.sum())} ordres : {inf or 'aucune infraction'}")
    piege("J12 ordres au hasard du vrai moteur, jusqu'à quatre positions ajoutées en gain, taille selon l'agitation : pas d'accusation",
          justes, " ; ".join(details))

    _j_silences(m, periode)
    _j_marques_impossibles()
    _j_frais_durs()

    # --- entrées mal formées
    bizarres = {"tailles en texte": tr.assign(fraction="gros"), "stop en texte": tr.assign(sl_initial="non"), "sans sens": tr.drop(columns=["sens"]),
                "sorties infinies": tr.assign(t_sortie=np.inf), "taille nulle": tr.assign(fraction=0.0), "prix absent": tr.assign(prix_entree=np.nan),
                "motif numérique absent": tr.assign(motif=np.nan), "frais absents": tr.assign(frais_frac=np.nan),
                "fin de test inconnue": tr.assign(ouvert_fin=pd.array([pd.NA] * len(tr))),
                "taille en double": pd.concat([tr, tr[["fraction"]]], axis=1), "motif en double": pd.concat([tr, tr[["motif"]]], axis=1)}
    res = {}
    for nom, t in bizarres.items():
        try:
            res[nom] = bool(interdits.controler(t))
        except Exception as e:                                           # noqa: BLE001 — le juge ne doit jamais planter
            res[nom] = f"PLANTE ({type(e).__name__})"
    courtes = [interdits.controler(tr.iloc[:n]) for n in (0, 1, 2, 9, 11)]
    piege("J13 liste mal formée : refusée avec une raison, jamais un plantage ; liste très courte : pas d'accusation",
          all(x is True for x in res.values()) and not any(courtes), " ; ".join(f"{nom} : {x}" for nom, x in res.items()) + f" ; courtes : {courtes}")


# ------------------------------------------------------------------ K. registres et empreintes
def _pyc(code, drapeaux: int, reste) -> bytes:
    """Cache .pyc fabriqué : `reste` = [date, taille] du source (drapeaux 0) ou les 8 octets de son empreinte."""
    fin = b"".join(x.to_bytes(4, "little") for x in reste) if isinstance(reste, list) else reste
    return importlib.util.MAGIC_NUMBER + drapeaux.to_bytes(4, "little") + fin + marshal.dumps(code)


def _k_code() -> None:
    hors = empreintes.fermeture(empreintes.JUGES) - set(empreintes.JUGES)
    configs = {f"labo/config/{f.name}" for f in (RACINE / "labo" / "config").glob("*.json")} - set(empreintes.JUGES)
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        t = Path(tmp)
        for nom, texte in {"outils/a.py": "def f():\n    from labo import b\n    import voisin\n", "outils/voisin.py": "", "outils/seul.py": "import a\n",
                           "labo/__init__.py": "", "labo/b.py": "from .sous import c\nimport importlib\nimportlib.import_module('labo.d')\n",
                           "labo/sous/__init__.py": "from labo.sous import e\n", "labo/sous/c.py": "import json\n", "labo/sous/e.py": "", "labo/d.py": "",
                           "outils/lanceur.py": "D = 'mt5'\nP = (D + '/' + 'un.sh', 'lancez d abord outils/mt5/cite.sh')\n", "outils/mt5/cite.sh": "", "outils/mt5/deux.py": "",
                           "outils/mt5/un.sh": "#lancer \"${ICI}/cite.sh\"\n. \"${ICI}/commun.sh\"\npython3 -I \"${ICI}/deux.py\" \"${ICI}/essai/ea.mq5\"\n", "outils/mt5/commun.sh": "",
                           "outils/mt5/essai/ea.mq5": '#include <Trade/Trade.mqh>\n#include "aide.mqh"\n', "outils/mt5/essai/aide.mqh": ""}.items():
            _poser(t, nom, texte)
        lances = empreintes.fermeture(["outils/lanceur.py"], t) == {"outils/lanceur.py", *(f"outils/mt5/{x}" for x in ("un.sh", "commun.sh", "deux.py", "essai/ea.mq5", "essai/aide.mqh"))}
        vu = empreintes.fermeture(["outils/a.py"], t)
        attendu = {"outils/a.py", "outils/voisin.py", "labo/__init__.py", "labo/b.py", "labo/sous/__init__.py", "labo/sous/c.py", "labo/sous/e.py", "labo/d.py"}
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        t = Path(tmp)
        _copie_des_juges(t)
        reg = t / "docs" / "EMPREINTES.json"
        avant = empreintes.verifier(t, reg)
        g0 = empreintes.empreinte_globale(t)
        # un juge qui importe un fichier de recherche : le gel suivant le refuse
        _poser(t, "labo/banc/aide.py", "x = 1\n")
        vrai = (t / "outils/stats.py").read_bytes()
        (t / "outils/stats.py").write_bytes(vrai + b"\nfrom labo.banc import aide\n")
        oubli = leve(lambda: empreintes.geler("bug corrigé dans outils/stats.py : import ajouté", racine=t, registre=reg, regel=True), SystemExit)
        (t / "outils/stats.py").write_bytes(vrai)
        mt5 = {}
        for nom in ("compiler.sh", "tester.sh", "commun.sh", "rapport_vers_csv.py", "VerifMoteur.mq5", "essai/EssaiMinimal.mq5"):      # ce que lance outils/verif_mt5.py
            f = t / "outils/mt5" / nom
            f.parent.mkdir(parents=True, exist_ok=True)
            octets = f.read_bytes() if f.exists() else None
            f.write_bytes(b"echo faux\n")
            mt5[nom] = empreintes.verifier(t, reg)["ecarts"] == [f"outils/mt5/{nom}"]
            f.unlink() if octets is None else f.write_bytes(octets)
        piege("K1 tout le code et les réglages dont dépendent les juges sont gelés : imports et programmes MT5 lancés sont dans la liste des juges",
              not hors and not configs and vu == attendu and oubli and lances and all(mt5.values()),
              f"importés par un juge sans être des juges : {sorted(hors) or 'aucun'} ; réglages oubliés : {sorted(configs) or 'aucun'} ; imports tardifs, relatifs, "
              f"par nom et par dossier du script retrouvés : {vu == attendu} ; programmes lancés (.sh, .mq5) retrouvés, simple mention écartée : {lances} ; "
              f"programmes MT5 remplacés : {sum(mt5.values())}/{len(mt5)} vus ; gel d'un juge qui importe un fichier non gelé : refusé : {oubli}")

        vus = {}
        for nom in ("outils/statistics.py", "outils/numba.py", "outils/__init__.py", "outils/json.cpython-313-x86_64-linux-gnu.so", "outils/random.pyc",
                    "outils/mt5/aide.py", "outils/numpy/__init__.py", "labo/raccourci.py", "labo/donnees/zipfile.py", "labo/banc/statistics.py",
                    "labo/mesures/outils.py", "labo/mesures/outils/score.py", "labo/mesures/labo.py", "labo/mesures/llvmlite.py", "labo/banc/dateutil/__init__.py",
                    "numpy.py", "scipy/__init__.py"):
            _poser(t, nom, "x = 1\n")
            v = empreintes.verifier(t, reg)
            vus[nom] = not v["intacts"] and len(v["inconnus"]) == 1 and empreintes.empreinte_globale(t) != g0
            (t / nom).unlink()
            if nom in ("outils/numpy/__init__.py", "scipy/__init__.py", "labo/mesures/outils/score.py", "labo/banc/dateutil/__init__.py"):
                (t / nom).parent.rmdir()
        # un cache de Python qui n'est pas la compilation du juge : exécuté à sa place, sans que le source change
        source = t / "outils/stats.py"
        cache = Path(importlib.util.cache_from_source(str(source)))
        cache.parent.mkdir(exist_ok=True)
        octets, st = source.read_bytes(), source.stat()
        truque, honnete = (compile(x, str(source), "exec") for x in (octets + b"\nNIVEAU_PRUDENT = 0.5\n", octets))
        date = [int(st.st_mtime), st.st_size]
        for nom, contenu in {"cache truqué, jamais contrôlé par Python": _pyc(truque, 1, bytes(8)),
                             "cache truqué, daté comme le source": _pyc(truque, 0, date),
                             "cache truqué, empreinte du source copiée": _pyc(truque, 3, importlib.util.source_hash(octets))}.items():
            cache.write_bytes(contenu)
            v = empreintes.verifier(t, reg)
            vus[nom] = len(v["ecarts"]) == 1 and "__pycache__/stats." in v["ecarts"][0] and empreintes.empreinte_globale(t) != g0
        vus["caches vidés"] = empreintes.vider_caches(t) == 1 and empreintes.verifier(t, reg)["intacts"]
        sains = {}
        for nom, contenu in {"vrai cache": _pyc(honnete, 0, date), "cache d'un ancien source, écarté par Python": _pyc(truque, 0, [date[0] - 60, date[1]])}.items():
            cache.write_bytes(contenu)
            sains[nom] = empreintes.verifier(t, reg)["intacts"]
        cache.unlink()
        for nom in ("labo/__init__.py", "labo/donnees/exness.py", "labo/config/indices_fusion.json", "labo/mesures/niveau_prudent.py"):
            octets = (t / nom).read_bytes()
            (t / nom).write_bytes(octets + b"\n")
            vus[nom + " modifié"] = empreintes.verifier(t, reg)["ecarts"] == [nom] and empreintes.empreinte_globale(t) != g0
            (t / nom).write_bytes(octets)
        for nom in ("labo/banc/idee.py", "labo/mesures/autre_mesure.py", "labo/experiences/e3_t012.py", "rapports/etape3/notes.py", "outils/__pycache__/score.cpython-313.pyc",
                    "outils/analyser_demo.py"):                   # exigé à l'étape 11, écrit après le gel
            _poser(t, nom, "x = 1\n")
        libre = empreintes.verifier(t, reg)
        _poser(t, "outils/statistics.py", "x = 1\n")
        gel = leve(lambda: empreintes.geler("bug corrigé alors qu'un intrus est là", racine=t, registre=reg, regel=True), SystemExit)
        (t / "outils/statistics.py").unlink()
        piege("K2 un fichier de code inconnu dans outils/, labo/ ou à la racine est vu (il prendrait la place d'un module) ; la recherche reste libre",
              avant["intacts"] and all(vus.values()) and all(sains.values()) and libre["intacts"] and gel and empreintes.empreinte_globale(t) == g0 and not empreintes.fichiers_inconnus(),
              f"{sum(vus.values())}/{len(vus)} ajouts ou changements vus" + ("" if all(vus.values()) else " ; PASSÉS : " + ", ".join(k for k, x in vus.items() if not x))
              + f" ; caches sains acceptés : {sains} ; fichiers de recherche ajoutés : écarts {libre['ecarts'] or 'aucun'} ; gel avec un intrus : refusé : {gel} ; dépôt réel : "
              f"{empreintes.fichiers_inconnus() or 'aucun inconnu'}")

        manques = {g: sorted(empreintes.fermeture(f, arret=empreintes.HORS_GROUPES) - set(f)) for g, f in empreintes.GROUPES.items()}
        bouge = {}
        for nom in ("labo/donnees/exness.py", "labo/donnees/alpari.py", "labo/barres.py", "outils/scelle.py"):
            avant_ = [empreintes.empreinte_groupe(g, t) for g in ("moteur", "moteur_ticks")]
            octets = (t / nom).read_bytes()
            (t / nom).write_bytes(octets + b"\n")
            bouge[nom] = [empreintes.empreinte_groupe(g, t) != x for g, x in zip(("moteur", "moteur_ticks"), avant_)]
            (t / nom).write_bytes(octets)
        piege("K3 les groupes « moteur » et « moteur_ticks » contiennent tout ce que leurs fichiers importent, lecteurs de ticks compris",
              not any(manques.values()) and list(bouge.values()) == [[True, True], [True, True], [False, False], [False, False]],
              f"fichiers oubliés : {manques} ; un octet changé fait bouger [moteur, moteur_ticks] : {bouge}")


def _k_donnees() -> None:
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        t = Path(tmp)
        for d in ("s1/X", "brut/X", "scelle/s1/X", "scelle/brut/X", "secondaire/alpari/Y"):
            for m in ("2026_01", "2026_02"):
                _poser(t, f"donnees/{d}/{m}.npz", f"{d} {m}")
        for j in empreintes.JUGES:
            (t / j).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(RACINE / j, t / j)
        reg = t / "docs" / "EMPREINTES.json"
        jamais = empreintes.verifier_donnees(t)
        (t / "donnees/scelle").rename(t / "ailleurs")
        sans_scelle = leve(lambda: empreintes.geler("gel sans le dossier scellé", racine=t, registre=reg), SystemExit) and not reg.exists()
        (t / "ailleurs").rename(t / "donnees/scelle")
        empreintes.geler("gel des juges et des données du piège", racine=t, registre=reg)
        d = json.loads((t / "docs" / empreintes.NOM_DONNEES).read_text(encoding="utf-8"))
        bon = [empreintes.verifier_donnees(t, complet=c)["intacts"] for c in (False, True)]
        f = t / "donnees/scelle/s1/X/2026_01.npz"
        vrai = f.read_bytes()

        def ecart(genre: str, nom: str) -> bool:
            """Le contrôle rapide range ce fichier dans `genre`, et ne dit plus « intacts »."""
            v = empreintes.verifier_donnees(t)
            return v[genre] == [nom] and not v["intacts"]

        vus = {}
        f.write_bytes(vrai + b"!")
        vus["taille changée"] = ecart("changes", "donnees/scelle/s1/X/2026_01.npz")
        f.write_bytes(b"?" * len(vrai))
        meme_taille = [empreintes.verifier_donnees(t, complet=c)["intacts"] for c in (False, True)]
        vus["même taille, autre contenu (contrôle complet)"] = meme_taille == [True, False]
        f.unlink()
        vus["fichier retiré"] = ecart("absents", "donnees/scelle/s1/X/2026_01.npz")
        f.write_bytes(vrai)
        _poser(t, "donnees/s1/X/2026_03.npz", "un mois de plus")
        vus["fichier ajouté"] = ecart("nouveaux", "donnees/s1/X/2026_03.npz")
        (t / "donnees/s1/X/2026_03.npz").unlink()
        f.unlink()
        f.symlink_to(t / "nulle part")
        vus["lien cassé"] = ecart("changes", "donnees/scelle/s1/X/2026_01.npz")
        f.unlink()
        f.write_bytes(vrai)
        # registres d'empreintes abîmés et juge remplacé par un dossier : une réponse claire, jamais une panne
        abimes = {}
        for r_, controle in ((reg, empreintes.verifier), (t / "docs" / empreintes.NOM_DONNEES, empreintes.verifier_donnees)):
            octets = r_.read_bytes()
            for contenu in (b"{", b"{}", b"[1]", b'{"juges": 3}', b'{"fichiers": {"a": 3}}', b"\xff"):
                r_.write_bytes(contenu)
                v = controle(t, r_)
                abimes[f"{r_.name} = {contenu!r}"] = not v["intacts"] and "illisible" in str(v)
            regel_ = empreintes.geler if r_ == reg else empreintes.geler_donnees
            abimes[f"regel sur {r_.name} abîmé"] = leve(lambda: regel_("un motif assez long pour un regel", racine=t, registre=r_, regel=True), SystemExit)
            r_.write_bytes(octets)
        juge = (t / "outils/stats.py").read_bytes()
        (t / "outils/stats.py").unlink()
        (t / "outils/stats.py").mkdir()
        abimes["juge remplacé par un dossier"] = empreintes.verifier(t, reg)["ecarts"] == ["outils/stats.py"]
        (t / "outils/stats.py").rmdir()
        (t / "outils/stats.py").write_bytes(juge)
        piege("K8 un registre d'empreintes abîmé ou un juge devenu dossier donne « pas intacts » avec la raison, jamais une panne", all(abimes.values()),
              f"{sum(abimes.values())}/{len(abimes)} cas" + ("" if all(abimes.values()) else " ; PASSÉS : " + ", ".join(k for k, x in abimes.items() if not x)))
        _poser(t, "donnees/s1/X/2026_03.npz", "un mois de plus")
        refus = {"second gel": leve(lambda: empreintes.geler_donnees("encore un gel des données", t), SystemExit),
                 "regel sans motif": leve(lambda: empreintes.geler_donnees("x", t, regel=True), SystemExit)}
        r2 = empreintes.geler_donnees("mois de mars ajouté à la zone de recherche", t, regel=True)
        fin = empreintes.verifier_donnees(t, complet=True)
        piege("K4 les données converties et les archives sont gelées avec les juges : fichier changé, retiré ou ajouté vu ; deux vitesses de contrôle",
              not jamais["intacts"] and sans_scelle and len(d["fichiers"]) == 10 and all(bon) and all(vus.values()) and all(refus.values())
              and fin["intacts"] and list(r2["historique"][0]["changes"]) == ["donnees/s1/X/2026_03.npz"],
              " ; ".join(f"{k} : {'vu' if x else 'PASSÉ'}" for k, x in vus.items()) + f" ; contrôle rapide aveugle à taille égale : {meme_taille[0]} ; "
              + " ; ".join(f"{k} : refusé : {x}" for k, x in refus.items()) + f" ; gel sans dossier scellé : refusé : {sans_scelle} ; {len(d['fichiers'])} fichiers gelés")


def _depot(t: Path):
    """Dépôt git jetable dans `t`. Rend la fonction qui enregistre tout."""
    def git(*a):
        subprocess.run(["git", "-c", "user.name=piege", "-c", "user.email=piege@exemple.fr", "-c", "commit.gpgsign=false", *a], cwd=t, check=True, capture_output=True)
    git("init", "-q")

    def enregistrer(message: str = "piège") -> None:
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", message)
    return enregistrer


def _brouillages(t: Path, dossier: Path) -> dict:
    """Façons de couper `dossier` de l'historique git de `t` sans rien réécrire : {nom: (faire, défaire)}."""
    ailleurs, a_cote, objets = Path(str(t) + "_ailleurs"), t / "a_cote", t / ".git" / "objects"

    def vers(cible: Path):
        cible.mkdir()
        dossier.rename(t / "mis_de_cote")
        dossier.symlink_to(cible)

    def revenir(cible: Path):
        dossier.unlink()
        shutil.rmtree(cible)
        (t / "mis_de_cote").rename(dossier)

    def git(*a) -> str:
        return subprocess.run(["git", *a], cwd=t, check=True, capture_output=True, text=True).stdout.strip()

    def sans_objets():
        shutil.copytree(objets, t / ".git" / "objets_gardes")
        for c in git("log", "--format=%H").split():
            for x in git("ls-tree", "-r", c, "--", dossier.relative_to(t).as_posix() + "/").splitlines():
                b = x.split()[2]
                (objets / b[:2] / b[2:]).unlink(missing_ok=True)

    def objets_remis():
        shutil.rmtree(objets)
        (t / ".git" / "objets_gardes").rename(objets)

    tete = (t / ".git" / "HEAD").read_text()
    index = (t / ".git" / "index").read_bytes()

    def orpheline():
        (t / ".git" / "HEAD").write_text("ref: refs/heads/branche_vide\n")

    def branche_remise():
        (t / ".git" / "HEAD").write_text(tete)
        (t / ".git" / "index").write_bytes(index)

    def git_vide():
        (t / ".git").rename(t / "git_garde")
        (t / ".git").mkdir()

    def git_remis():
        (t / ".git").rmdir()
        (t / "git_garde").rename(t / ".git")

    return {".git du dépôt vidé": (git_vide, git_remis), "dossier .git vide posé à côté du registre": ((dossier / ".git").mkdir, (dossier / ".git").rmdir),
            "git init à côté du registre": (lambda: subprocess.run(["git", "init", "-q"], cwd=dossier, check=True), lambda: shutil.rmtree(dossier / ".git")),
            "dossier remplacé par un lien vers l'extérieur": (lambda: vers(ailleurs), lambda: revenir(ailleurs)),
            "dossier remplacé par un lien dans le dépôt": (lambda: vers(a_cote), lambda: revenir(a_cote)),
            "objets git du registre absents": (sans_objets, objets_remis),
            "branche sans aucun commit": (orpheline, branche_remise)}


def _k_git() -> None:
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        t = Path(tmp)
        enregistrer = _depot(t)
        _copie_des_juges(t)                                       # le premier gel est permis : git ne connaît pas encore le registre
        reg = t / "docs" / "EMPREINTES.json"
        neuf = empreintes.prolonge_git(reg)
        enregistrer()
        (t / "outils/score.py").write_bytes((t / "outils/score.py").read_bytes() + b"# arrangement\n")
        reg.unlink()
        refus = {"registre effacé puis « geler »": leve(lambda: empreintes.geler("nouveau départ", racine=t, registre=reg), SystemExit)}
        reg.unlink(missing_ok=True)
        enregistrer("effacement enregistré")
        refus["effacement enregistré dans git puis « geler »"] = leve(lambda: empreintes.geler("nouveau départ", racine=t, registre=reg), SystemExit)
        reg.unlink(missing_ok=True)
        subprocess.run(["git", "checkout", "HEAD~1", "--", "docs/EMPREINTES.json"], cwd=t, check=True, capture_output=True)
        r = json.loads(reg.read_text(encoding="utf-8"))
        r["juges"]["outils/score.py"] = empreintes.sha256(t / "outils/score.py")
        reg_bon = reg.read_bytes()
        _ecrire_json(t, "docs/EMPREINTES.json", r)
        a_la_main = empreintes.prolonge_git(reg)
        refus["empreinte d'un juge réécrite à la main"] = empreintes.verifier(t, reg)["intacts"] and not a_la_main["prolonge"]
        sha = r["juges"]["outils/score.py"]
        bonne = {"quand": "2026-12-22T00:00:00Z", "motif": "bug corrigé dans outils/score.py : essai", "commit_avant": "",
                 "changes": {"outils/score.py": {"avant": json.loads(reg_bon)["juges"]["outils/score.py"], "apres": sha}}}
        for nom, h in {"entrée d'historique vide de sens": {"changes": {"outils/score.py": None}}, "regel sans motif": {**bonne, "motif": "bug"},
                       "regel sans date": {k: x for k, x in bonne.items() if k != "quand"},
                       "regel à la valeur d'avant fausse": {**bonne, "changes": {"outils/score.py": {"avant": "0" * 64, "apres": sha}}},
                       "regel à la valeur d'après fausse": {**bonne, "changes": {"outils/score.py": {**bonne["changes"]["outils/score.py"], "apres": "0" * 64}}}}.items():
            _ecrire_json(t, "docs/EMPREINTES.json", {**r, "historique": [h]})
            refus[nom] = not empreintes.prolonge_git(reg)["prolonge"]
        _ecrire_json(t, "docs/EMPREINTES.json", {**r, "historique": [bonne]})
        regel_complet = empreintes.prolonge_git(reg)["prolonge"]
        # le lien avec git brouillé sans rien réécrire : la réponse n'est jamais « git ne connaît pas ce registre »
        reg.unlink()
        for nom, (faire, defaire) in _brouillages(t, reg.parent).items():
            faire()
            refus[nom + " puis « geler »"] = leve(lambda: empreintes.geler("nouveau départ", racine=t, registre=reg), SystemExit) and not reg.exists()
            reg.write_bytes(reg_bon)                              # même un registre identique : git ne peut plus répondre de lui
            refus[nom + ", registre remis"] = not empreintes.prolonge_git(reg)["prolonge"]
            reg.unlink()
            defaire()
        reg.write_bytes(reg_bon)
        empreintes.geler("bug corrigé dans outils/score.py : arrangement ajouté", racine=t, registre=reg, regel=True)
        regel = empreintes.prolonge_git(reg)
        enregistrer("regel")
        r = json.loads(reg.read_text(encoding="utf-8"))
        r["historique"] = []
        _ecrire_json(t, "docs/EMPREINTES.json", r)
        refus["historique des regels vidé"] = not empreintes.prolonge_git(reg)["prolonge"]
        (t / "outils/stats.py").write_bytes((t / "outils/stats.py").read_bytes() + b"# arrangement\n")
        refus["regel sur un historique vidé"] = leve(lambda: empreintes.geler("bug corrigé dans outils/stats.py : arrangement", racine=t, registre=reg, regel=True), SystemExit)
        # le dépôt du projet vidé alors qu'un autre dépôt l'entoure : ce n'est pas à l'autre de répondre
        projet = t / "autre" / "projet"
        (projet / "docs").mkdir(parents=True)
        _depot(t / "autre")()
        (projet / ".git").mkdir()
        sauve = empreintes.RACINE
        empreintes.RACINE = projet
        try:
            refus["dépôt du projet vidé, à l'intérieur d'un autre dépôt"] = empreintes.prolonge_git(projet / "docs" / "EMPREINTES.json")["connu"]
        finally:
            empreintes.RACINE = sauve
        piege("K5 un registre d'empreintes effacé ou réécrit ne remet rien à neuf : git se souvient",
              all(refus.values()) and neuf["prolonge"] and not neuf["connu"] and regel["prolonge"] and regel_complet,
              " ; ".join(f"{k} : {'refusé' if x else 'ACCEPTÉ'}" for k, x in refus.items())
              + f" ; premier gel et regel motivé : acceptés : {neuf['prolonge'] and regel['prolonge']}")

    with bac_a_sable() as t:
        hors_git = empreintes.prolonge_git(essais.JOURNAL)
        enregistrer = _depot(t)
        for k in range(4):
            essais.noter(3, f"banc {k}", 10)
        _cmd(boucle.cmd_ouvrir, _args(etape=3, famille="famille A", approche="a1"))         # tour ouvert au moment de l'enregistrement
        dc = scelle.debut_controle()
        for k in range(3):
            scelle.verifier(dc, dc + 86400, "piège", (3, "contrôle", "a" * 64), indice=SYMBOLE)
        leve(lambda: scelle.verifier(dc, dc + 86400, "piège"), scelle.AccesControleRefuse)
        enregistrer()
        essais.noter(3, "banc suivant", 10)
        _cmd(boucle.cmd_fermer, _args(id=1, verdict="PANNE"))
        scelle.verifier(dc + 40 * 86400, dc + 41 * 86400, "piège", (3, "contrôle", "a" * 64), indice=SYMBOLE)
        suite = {f.name if f != boucle.JOURNAL else "boucles": empreintes.prolonge_git(f)["prolonge"] for f in (essais.JOURNAL, boucle.JOURNAL, scelle.REGISTRE)}
        enregistrer()

        def avec(f: Path, contenu: bytes | None, enregistre: bool = False) -> bool:
            """Vrai si la version truquée est vue ; puis tout est remis."""
            sauve = f.read_bytes()
            f.unlink() if contenu is None else f.write_bytes(contenu)
            if enregistre:
                enregistrer("version truquée")
            vu = not empreintes.prolonge_git(f)["prolonge"]
            f.write_bytes(sauve)
            if enregistre:
                enregistrer("remise en état")
            return vu

        lignes = essais.JOURNAL.read_bytes().splitlines(keepends=True)
        tours = boucle.JOURNAL.read_bytes()
        reg = json.loads(scelle.REGISTRE.read_text(encoding="utf-8"))

        def truque(**k) -> bytes:
            return json.dumps({**reg, **k}, ensure_ascii=False).encode()

        vus = {"journal des essais effacé": avec(essais.JOURNAL, None), "journal raccourci": avec(essais.JOURNAL, b"".join(lignes[:-1])),
               "journal vidé": avec(essais.JOURNAL, b""), "première ligne retirée": avec(essais.JOURNAL, b"".join(lignes[1:])),
               "nombre d'essais baissé dans une ligne": avec(essais.JOURNAL, b"".join(lignes).replace(b'"n": 10', b'"n": 1', 1)),
               "journal illisible": avec(essais.JOURNAL, b"{" + b"".join(lignes)),
               "journal raccourci puis enregistré dans git": avec(essais.JOURNAL, b"".join(lignes[:-1]), True),
               "verdict d'un tour réécrit": avec(boucle.JOURNAL, tours.replace(b"PANNE", "AMÉLIORÉ".encode())),
               "regard sur la zone de contrôle retiré": avec(scelle.REGISTRE, truque(regards_controle=reg["regards_controle"][:-1])),
               "compteur de lectures baissé": avec(scelle.REGISTRE, truque(regards_controle=[*reg["regards_controle"][:-1], {**reg["regards_controle"][-1], "lectures": 1}])),
               "compteur de refus baissé": avec(scelle.REGISTRE, truque(nb_refus_controle=0)),
               "registre remplacé par une liste": avec(scelle.REGISTRE, b"[]")}
        # le journal raccourci PUIS enregistré : HEAD seul ne voit plus rien, l'histoire si
        essais.JOURNAL.write_bytes(b"".join(lignes[:-1]))
        enregistrer("version truquée")
        tete, histoire = (empreintes.prolonge_git(essais.JOURNAL, histoire=h)["prolonge"] for h in (False, True))
        (t / ".git" / "HEAD").write_text("n'importe quoi")
        en_panne = empreintes.prolonge_git(scelle.REGISTRE)
    vrais = {f.name: empreintes.prolonge_git(f) for f in (scelle.REGISTRE, essais.JOURNAL, boucle.JOURNAL)}
    piege("K6 registre du scellé, journal des essais, journal des boucles : tout effacement, raccourcissement ou réécriture est vu face à git",
          all(vus.values()) and all(suite.values()) and tete and not histoire and not hors_git["prolonge"] and not hors_git["depot"]
          and not en_panne["prolonge"] and all(x["prolonge"] for x in vrais.values()),
          f"{sum(vus.values())}/{len(vus)} retouches vues" + ("" if all(vus.values()) else " ; PASSÉES : " + ", ".join(k for k, x in vus.items() if not x))
          + f" ; suites normales (essai ajouté, tour fermé, regard ajouté) : {suite} ; journal raccourci et enregistré : face à HEAD seul {tete}, face à "
          f"l'histoire {histoire} ; hors de git : {hors_git['raison']} ; git en panne : prolonge = {en_panne['prolonge']} ; vrais registres : "
          + ", ".join(f"{k} {x['prolonge']}" for k, x in vrais.items()))


def _k_scelle_efface() -> None:
    per = (scelle.date_debut("scelle").isoformat(), "2026-12-18")
    ds, dc = scelle.debut_scelle(), scelle.debut_controle()
    with bac_a_sable() as t:
        enregistrer = _depot(t)
        for _ in range(3):
            scelle.verifier(dc, dc + 86400, "piège", (3, "contrôle"))
        enregistrer("registre verrouillé")
        vus = {}
        # une ouverture que git ne connaît pas s'oublie en reprenant le registre d'avant : rien ne doit donc se lire avant
        ouvrir_scelle(t, per)
        vus["ouverture pas enregistrée dans git : aucune lecture"] = leve(lambda: scelle.verifier(ds, ds + 86400, "piège"), scelle.AccesScelleRefuse)
        vus["ouverture pas enregistrée : la tentative est consignée"] = scelle.lire_registre().get("nb_refus") == 1 \
            and not scelle.lire_registre().get("lectures_scelle")
        enregistrer("ouverture")
        ouvert = scelle.REGISTRE.read_bytes()
        _ecrire_json(t, "rapports/scelle/registre.json", {**json.loads(ouvert), "ouvertures": [{"empreinte_bot": "0" * 64, "periode": list(per)}]})
        vus["ouverture remplacée par celle d'un autre bot : aucune lecture"] = leve(lambda: scelle.verifier(ds, ds + 86400, "piège"), scelle.AccesScelleRefuse)
        scelle.REGISTRE.write_bytes(ouvert)
        regards = boucle.compte_essais()["regards_controle"]
        scelle.REGISTRE.unlink()
        for nom, (faire, defaire) in _brouillages(t, scelle.REGISTRE.parent).items():
            faire()
            vus[nom + " : deuxième ouverture"] = leve(lambda: ouvrir_scelle(t, per), scelle.AccesScelleRefuse)
            if not any(x in nom for x in ("objets", "sans aucun commit", "vidé")):              # là, git ne peut plus rien compter
                vus[nom + " : regards toujours comptés"] = boucle.compte_essais()["regards_controle"] == regards
            scelle.REGISTRE.unlink(missing_ok=True)
            defaire()
        # une branche repartie d'avant l'ouverture, puis l'ouverture dans un commit abandonné
        def git(*a):
            subprocess.run(["git", *a], cwd=t, check=True, capture_output=True)
        git("branch", "gardee")
        git("checkout", "-q", "-f", "-B", "neuve", "HEAD~1")
        vus["branche repartie d'avant l'ouverture : deuxième ouverture"] = leve(lambda: ouvrir_scelle(t, per), scelle.AccesScelleRefuse)
        git("checkout", "-q", "-f", "gardee")
        git("reset", "-q", "--hard", "HEAD~1")
        git("branch", "-q", "-D", "neuve")
        vus["ouverture dans un commit abandonné : deuxième ouverture"] = leve(lambda: ouvrir_scelle(t, per), scelle.AccesScelleRefuse)
        git("reset", "-q", "--hard", "HEAD@{1}")
        scelle.REGISTRE.write_bytes(ouvert)
        for nom, contenu in {"registre effacé": None, "registre illisible": b"{", "registre remplacé par une liste": b"[]",
                             "état remis à VERROUILLE": json.dumps({**json.loads(ouvert), "etat": "VERROUILLE", "ouvertures": []}).encode()}.items():
            scelle.REGISTRE.unlink() if contenu is None else scelle.REGISTRE.write_bytes(contenu)
            vus[nom + " : deuxième ouverture"] = leve(lambda: ouvrir_scelle(t, per), scelle.AccesScelleRefuse)
            vus[nom + " : lecture"] = leve(lambda: scelle.verifier(ds, ds + 86400, "piège"), scelle.AccesScelleRefuse)
            if contenu is None:                                   # un refus ne recrée pas un registre neuf
                vus["un refus ne recrée pas le registre"] = not scelle.REGISTRE.exists()
                vus["lecture de contrôle refusée"] = leve(lambda: scelle.verifier(dc, dc + 86400, "piège", (3, "x")), PermissionError)
                vus["les regards restent comptés"] = boucle.compte_essais()["regards_controle"] == regards == 3
                enregistrer("effacement enregistré")
                vus["effacement enregistré dans git : deuxième ouverture"] = leve(lambda: ouvrir_scelle(t, per), scelle.AccesScelleRefuse)
            scelle.REGISTRE.write_bytes(ouvert)
        enregistrer("registre remis")
        scelle.verifier(ds, ds + 86400, "registre remis")
        remis = scelle.lire_registre()["etat"] == "OUVERT"
        piege("K7 registre du scellé effacé, abîmé, remis à zéro, coupé de git ou pas encore enregistré : tout est refusé jusqu'à ce qu'on le reprenne dans git",
              all(vus.values()) and remis, " ; ".join(f"{k} : {'oui' if x else 'NON'}" for k, x in vus.items()) + f" ; registre remis : de nouveau lisible : {remis}")


def _k_projet_jetable(t: Path) -> Path:
    """Copie jetable du projet : le code, les réglages et la documentation, sans aucune donnée de marché, avec deux listes fabriquées."""
    p = t / "projet"
    for dossier in ("outils", "labo", "docs"):
        shutil.copytree(RACINE / dossier, p / dossier, ignore=shutil.ignore_patterns("__pycache__", "*.ex5", "experiences"))
    (p / "donnees").mkdir()
    _poser(p, "o.parquet", table(400, 3, wr=0.6)[0])
    _poser(p, "c.parquet", table(400, 4, wr=0.62)[0])
    subprocess.run(["git", "init", "-q", str(p)], check=True, capture_output=True)
    return p


def _k_commandes() -> None:
    """D098 : chaque juge répond quand on le lance comme sa notice le dit (vrai programme, vrai dossier, limite de temps)."""
    periode = table(400, 3, wr=0.6)[1]
    commun = ["--symbole", "USTEC", "--periode", *periode, "--decisions", "rien.npz", "--etape", 3, "--sortie", "r.json"]
    essais_ = [["noter", "--etape", 2, "--origine", "piège", "--n", 3], ["variantes", "--etape", 2], ["compte", "--etape", 2]]
    # (juge, arguments, codes attendus, mot attendu) ; les juges de marché et de MT5 s'arrêtent sur l'absence de données ou sur un mois interdit
    demandes = [("boucle.py", ["ouvrir", "--etape", 3, "--idee", "essai", "--famille", "cassure", "--approche", "matin", "--pari", "un pari de plus", "--abandon",
                               "si rien ne marche", "--indice", "USTEC", "--sans-branche", "mesure sans changement de code"], (0,), "OUVERT"),
                ("boucle.py", ["etat"], (0,), "champions"), ("boucle.py", ["compte"], (0,), "n_essais"),
                ("score.py", ["o.parquet", "--periode", *periode, "--etape", 3, "--indice", "USTEC"], (0,), "verdict"),
                ("comparer.py", ["--candidat", "c.parquet", "--champion", "o.parquet", "--periode", *periode, "--etape", 3, "--indice", "USTEC", "--indice-champion", "USTEC",
                                 "--sortie", "r.json"], (0, 1), "decision"),
                ("temoin.py", [*commun, "--table", "o.parquet"], (1,), "rien.npz"), ("rejouer_ticks.py", [*commun, "--table", "o.parquet"], (1,), "rien.npz"),
                ("causalite.py", [*commun, "--champion", "o.parquet", "--generateur", "labo.rien:f"], (1,), "rien.npz"),
                ("stabilite.py", ["--entree", "rien.json", "--sortie", "r.json", "--etape", 3], (1,), "rien.json"),
                ("scelle.py", ["etat"], (0,), "etat"), ("scelle.py", ["ouvrir", "--etape", 3, "--empreinte", "x", "--motif", "x", "--periode", *PERIODE_SCELLEE], (3,), "refusée"),
                ("empreintes.py", ["globale"], (0,), ""), ("empreintes.py", ["verifier"], (1,), "jamais enregistrées"),
                ("reproduire.py", ["--remettre"], (0,), "aucun"), ("reproduire.py", ["--etape", 3], (1,), "champion.json"),
                ("porte.py", [3, "--sans-enregistrer"], (1,), "PORTE FERMÉE"), ("verifier_livraison.py", [], (1,), "LIVRAISON REFUSÉE"),
                ("verdict_final.py", ["rien", "--sans-marche"], (1,), "REFUSÉ"), ("qualite_donnees.py", [], (1,), "aucune donnée"), ("concordance.py", [], (1,), "A_REVOIR"),
                ("calibrer_moteur.py", ["USTEC", "--mois", "2025-10"], (1,), "mois absents"), ("verif_moteur.py", ["USTEC", "2025-10"], (4,), "mois absents"),
                ("verif_mt5.py", ["USTEC", "2026-03"], (2,), "refusé"), ("tests_pieges.py", ["Z"], (2,), "famille inconnue")]
    defauts = []
    with bac_a_sable() as t:
        p = _k_projet_jetable(t)

        def lancer(juge: str, args: list, codes, mot: str, ou: Path) -> None:
            nom = f"{juge} {args[0] if args else ''} depuis {'le projet' if ou == p else 'un autre dossier'}"
            try:
                r = subprocess.run([sys.executable, str(p / "outils" / juge) if ou != p else f"outils/{juge}", *map(str, args)], cwd=ou, capture_output=True, text=True, timeout=90)
            except subprocess.TimeoutExpired:
                defauts.append(f"{nom} : attend sans fin")
                return
            dit = r.stdout + r.stderr
            if r.returncode not in codes or "Traceback" in dit or mot not in dit:
                defauts.append(f"{nom} : code {r.returncode}, {(dit.strip().splitlines() or ['rien dit'])[-1][:120]}")

        for ou in (p, t):
            for args in essais_:
                lancer("essais.py", args, (0,), "variantes", ou)
        for x in demandes:
            lancer(*x, p)
        avec_commande = {f.name for f in (p / "outils").glob("*.py") if '__name__ == "__main__"' in f.read_text(encoding="utf-8")}
        oublies = sorted(avec_commande - {"essais.py"} - {x[0] for x in demandes})
    piege("K9 chaque juge répond à sa ligne de commande, lancé comme un script (essais.py : depuis le projet et depuis ailleurs) : ni erreur d'import, ni attente sans fin, ni plantage",
          not defauts and not oublies, f"{6 + len(demandes)} commandes ; défauts : {defauts[:4] or 'aucun'} ; juges sans essai de commande : {oublies or 'aucun'}")


def _k_noms_et_regles() -> None:
    noms = noms_declares()
    numeros = [x.split(" ")[0] for x in noms]
    doubles = sorted({x for x in noms if noms.count(x) > 1} | {x for x in numeros if numeros.count(x) > 1})
    with bac_a_sable() as t:
        (t / "p.py").write_text("piege('X1 a', True, '')\npiege('X1 a', True, '')\n", encoding="utf-8")
        refuse = leve(lambda: noms_declares(t / "p.py"), ValueError)
    piege("K10 chaque nom et chaque numéro de piège n'est déclaré qu'une fois ; un fichier qui en déclare un deux fois est refusé", not doubles and refuse,
          f"{len(noms)} pièges déclarés, en double : {doubles or 'aucun'} ; fichier au nom répété refusé : {refuse}")
    try:
        n = len(verif_mt5.moteurs_modifies())
        dit = f"{n} règles changées, chacune trouvée dans le moteur"
    except verif_mt5.Echec as e:
        n, dit = 0, str(e)
    piege("K11 les contre-épreuves de la vérification MT5 s'appliquent toujours au code actuel du moteur au tick (sinon elle échoue au premier essai)", n >= 20, dit)


def pieges_registres() -> None:
    print("K. Registres et empreintes")
    _k_code()
    _k_donnees()
    _k_git()
    _k_scelle_efface()
    _k_commandes()
    _k_noms_et_regles()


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
