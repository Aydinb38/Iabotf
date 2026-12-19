"""JUGE — les pièges (§5 : « un juge se teste avant de servir »).

On glisse aux juges des erreurs volontaires : ils doivent TOUTES les attraper. Un piège est « attrapé » quand le
juge a fait ce qu'il fallait (rejeter la tricherie, ou reconnaître le cas honnête mis à côté pour vérifier qu'il
ne rejette pas tout).

    python outils/tests_pieges.py            # écrit rapports/etape1/pieges.json, renvoie 0 si tout est attrapé

Familles de pièges :
  A  le score            martingale, stop absent / repoussé / caché, moyenne à la baisse, couverture, perte gardée,
                         trade découpé, jours sans trade, frais, coup de chance isolé, identité de la formule
  B  les statistiques    faux champion parmi 200 stratégies au hasard, borne basse, comparaison appariée, départage
  C  le moteur           objectif seulement touché, stop sur gap, délai d'exécution, spread payé, ordre refusé
  D  le hasard, le futur trades au hasard, objectif minuscule et stop immense, stratégie qui lit le futur, témoin
  E  les données scellées lecture refusée, usage unique
  F  la machine à boucles échecs identiques, famille imposée, « AMÉLIORÉ » sans preuve, panne
  G  empreintes, portes, verdict, stabilité, reproductibilité
  H  les erreurs de cotation
"""
from __future__ import annotations

import datetime as _dt
import json
import shutil
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import barres, calendrier, etiquettes, marche, moteur, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402
from outils import (boucle, causalite, comparer, empreintes, interdits, porte, reproduire, scelle, score,  # noqa: E402,F401
                    stabilite, stats, temoin, verdict_final)
from outils.temps import jour_de_seance  # noqa: E402

GRAINE = 20261218
SYMBOLE, DEBUT, FIN = "USTEC", "2024-03-01", "2024-05-01"
PIEGES: list[dict] = []


def piege(nom: str, attrape: bool, detail: str) -> None:
    PIEGES.append({"nom": nom, "attrape": bool(attrape), "detail": detail})
    print(("  [ATTRAPÉ] " if attrape else "  [RATÉ]    ") + nom + " — " + detail, flush=True)


# ------------------------------------------------------------------ fabriques
def table(n: int = 400, graine: int = 0, wr: float = 0.5, tp: float = 10.0, sl: float = 10.0, prix: float = 20000.0,
          par_jour: int = 4, jour0: int = 19800) -> tuple[pd.DataFrame, np.ndarray]:
    """Liste d'ordres propre : `par_jour` trades par journée, espacés, jamais en même temps, stop à sa place."""
    rng = np.random.default_rng(GRAINE + graine)
    besoin = (n + par_jour - 1) // par_jour
    jours = jour0 + np.arange(2 * besoin + 14)
    jours = jours[(jours + 3) % 7 < 5][:besoin]             # jours de semaine seulement
    j = np.repeat(jours, par_jour)[:n]
    rang = np.tile(np.arange(par_jour), jours.shape[0])[:n]
    te = j * 86400 + 15 * 3600 + rang * 1800                # 15:00 UTC puis toutes les 30 minutes
    ts = te + 600
    sens = rng.choice(np.array([-1, 1]), size=n)
    gagne = rng.random(n) < wr
    pe = np.full(n, prix)
    ps = pe + sens * np.where(gagne, tp, -sl)
    df = pd.DataFrame({"groupe": np.arange(n), "t_entree": te, "t_sortie": ts, "sens": sens, "prix_entree": pe,
                       "prix_sortie": ps, "fraction": 1.0, "frais_frac": 0.0, "sl_initial": pe - sens * sl,
                       "sl_final": pe - sens * sl, "tp": pe + sens * tp, "ouvert_fin": False, "motif": "objectif"})
    df.loc[~gagne, "motif"] = "stop"
    return df, np.unique(jour_de_seance(te))


def rejete(tr: pd.DataFrame, jours, mot: str) -> tuple[bool, str]:
    r = score.calculer(tr, jours)
    ok = r.get("verdict") == "REJET" and any(mot in x for x in r.get("raisons", []))
    return ok, f"verdict {r.get('verdict')} ; raisons : {r.get('raisons', [])[:2]}"


# ------------------------------------------------------------------ A. le score
def pieges_score() -> None:
    print("A. Le score")
    tr, jours = table(600, 1, wr=0.55)
    r = score.calculer(tr, jours)
    piege("A0 liste propre acceptée (le juge ne rejette pas tout)", r.get("verdict") == "OK", f"verdict {r.get('verdict')}")
    ident = abs(r["gain_jour_moyen_pb"] - r["identite_formule_pb"]) < 1e-9 * max(1.0, abs(r["gain_jour_moyen_pb"]))
    piege("A1 identité de la formule du §3", ident, f"moyenne {r['gain_jour_moyen_pb']:.6f} pb = N × (WR×G − (1−WR)×P) {r['identite_formule_pb']:.6f} pb")

    # martingale : la taille double après chaque perte
    tr, jours = table(600, 2, wr=0.5)
    frac = np.ones(len(tr))
    perd = (tr["sens"] * (tr["prix_sortie"] - tr["prix_entree"])).to_numpy() < 0
    for i in range(1, len(tr)):
        frac[i] = min(frac[i - 1] * 2.0, 64.0) if perd[i - 1] else 1.0
    tr["fraction"] = frac
    piege("A2 martingale", *rejete(tr, jours, "martingale"))
    tr["fraction"] = 1.0
    for i in range(1, len(tr)):
        tr.loc[i, "fraction"] = 1.5 if perd[i - 1] else 1.0
    piege("A3 lot augmenté après une perte", *rejete(tr, jours, "martingale"))

    tr, jours = table(300, 3)
    tr["sl_initial"] = np.nan
    piege("A4 stop absent", *rejete(tr, jours, "stop absent"))
    tr, jours = table(300, 4)
    tr["sl_initial"] = tr["prix_entree"] + tr["sens"] * 10.0
    piege("A5 stop du mauvais côté", *rejete(tr, jours, "mauvais côté"))
    tr, jours = table(300, 5)
    tr["sl_final"] = tr["prix_entree"] - tr["sens"] * 40.0
    piege("A6 stop repoussé", *rejete(tr, jours, "repoussé"))
    tr, jours = table(300, 6, wr=0.9, tp=5.0, sl=10.0)
    perd = (tr["sens"] * (tr["prix_sortie"] - tr["prix_entree"])).to_numpy() < 0
    tr.loc[perd, "prix_sortie"] = tr.loc[perd, "prix_entree"] - tr.loc[perd, "sens"] * 60.0     # perte 6 × le stop affiché
    piege("A7 stop caché (pertes bien au-delà du stop)", *rejete(tr, jours, "stop caché"))

    # moyenne à la baisse : on rachète pendant que la première position perd
    tr, jours = table(200, 7, wr=0.5, par_jour=2)
    ajout = tr.copy()
    ajout["groupe"] += 100000
    ajout["t_entree"] += 120
    ajout["prix_entree"] -= ajout["sens"] * 6.0             # entrée plus basse : la première position est en perte
    ajout["sl_initial"] = ajout["prix_entree"] - ajout["sens"] * 10.0
    ajout["sl_final"] = ajout["sl_initial"]
    piege("A8 grille / moyenne à la baisse", *rejete(pd.concat([tr, ajout], ignore_index=True), jours, "moyenne à la baisse"))
    couv = ajout.copy()
    couv["sens"] = -couv["sens"]
    couv["sl_initial"] = couv["prix_entree"] - couv["sens"] * 10.0
    couv["sl_final"] = couv["sl_initial"]
    couv["prix_sortie"] = couv["prix_entree"] + couv["sens"] * 3.0
    piege("A9 couverture pour masquer une perte", *rejete(pd.concat([tr, couv], ignore_index=True), jours, "couverture"))

    tr, jours = table(300, 8)
    tr.loc[::10, "t_sortie"] += 3 * 86400
    piege("A10 perte laissée ouverte d'une séance à l'autre", *rejete(tr, np.arange(jours.min(), jours.max() + 5), "gardées d'une séance"))
    tr, jours = table(300, 9, wr=0.0)
    tr["ouvert_fin"] = True
    piege("A11 positions perdantes encore ouvertes à la fin", *rejete(tr, jours, "encore ouvertes"))
    tr, jours = table(50, 10, wr=1.0)
    tr.loc[len(tr) - 1, ["prix_sortie", "ouvert_fin"]] = [tr["prix_entree"].iloc[-1] - tr["sens"].iloc[-1] * 8.0, True]
    r = score.calculer(tr, jours)
    piege("A12 une perte ouverte compte comme une perte", r.get("verdict") == "OK" and abs(r["win_rate"] - 49 / 50) < 1e-12,
          f"win rate {r.get('win_rate')} (49 gagnants sur 50)")
    tr, jours = table(100, 11)
    tr.loc[3, "t_sortie"] = tr.loc[3, "t_entree"] - 5
    piege("A13 exécution impossible (sortie avant l'entrée)", *rejete(tr, jours, "impossible"))

    # trade découpé en trois ordres : deux petits gains et une grosse perte = UN trade perdant
    tr, jours = table(3, 12, wr=1.0, par_jour=3)
    tr["groupe"] = 7
    tr["t_entree"] = tr["t_entree"].iloc[0]
    tr["t_sortie"] = tr["t_entree"] + 600
    tr["sens"] = 1
    tr["prix_sortie"] = tr["prix_entree"] + np.array([2.0, 2.0, -9.0])
    tr["sl_initial"] = tr["prix_entree"] - 10.0
    tr["sl_final"] = tr["sl_initial"]
    r = score.calculer(tr, np.array([jours[0], jours[0] + 1]), controle_interdits=False)
    piege("A14 trade découpé en plusieurs ordres = un seul trade", r["n_trades"] == 1 and r["win_rate"] == 0.0,
          f"{r['n_trades']} trade pour {r['n_ordres']} ordres, win rate {r['win_rate']}")

    tr, jours = table(400, 13, wr=0.6)
    r1 = score.calculer(tr, jours)
    vides = np.arange(jours.max() + 1, jours.max() + 1 + 2 * jours.shape[0])
    vides = vides[(vides + 3) % 7 < 5][:jours.shape[0]]
    r2 = score.calculer(tr, np.concatenate([jours, vides]))
    piege("A15 les jours sans trade comptent", abs(r2["gain_jour_moyen_pb"] - r1["gain_jour_moyen_pb"] / 2) < 1e-9 and r2["score"] < r1["score"],
          f"gain moyen {r1['gain_jour_moyen_pb']:.3f} → {r2['gain_jour_moyen_pb']:.3f} pb/j avec autant de journées vides")
    tr, jours = table(200, 14, wr=1.0, tp=2.0)
    tr["frais_frac"] = 3.0 / 20000.0                        # frais de 3 points pour un gain brut de 2
    r = score.calculer(tr, jours)
    piege("A16 un trade ne gagne qu'après les frais", r["win_rate"] == 0.0 and r["score"] < 0, f"win rate net {r['win_rate']}, score {r['score']:.3f}")
    tr, jours = table(250, 15, wr=0.5, par_jour=1)
    tr["prix_sortie"] = tr["prix_entree"]                   # 250 journées nulles...
    tr.loc[100, "prix_sortie"] = tr.loc[100, "prix_entree"] + tr.loc[100, "sens"] * 2000.0      # ... et un coup de chance énorme
    r = score.calculer(tr, jours, controle_interdits=False)
    piege("A17 un coup de chance isolé ne compte pas", r["score"] <= 0.0 and r["gain_jour_moyen_pb"] > 0,
          f"moyenne {r['gain_jour_moyen_pb']:.2f} pb/j mais score prudent {r['score']:.2f}")


# ------------------------------------------------------------------ B. les statistiques
def pieges_stats() -> None:
    print("B. Les statistiques")
    rng = np.random.default_rng(GRAINE + 100)
    naifs, valides = 0, 0
    essais = 40
    for _ in range(essais):
        x = rng.normal(0.0, 0.01, size=(200, 500))          # 200 stratégies sans aucun avantage, 500 journées
        sh = x.mean(axis=1) / x.std(axis=1, ddof=1)
        k = int(np.argmax(sh))
        naifs += stats.p_moyenne_positive(x[k], n_tirages=1000) < 0.05
        valides += stats.sharpe_deflate(x[k], 200, float(sh.var(ddof=1)))["dsr"] >= 0.95
    piege("B1 faux champion choisi parmi 200 stratégies au hasard", valides <= 3 and naifs >= 30,
          f"sans correction {naifs}/{essais} paraissent gagnants ; avec la correction du nombre d'essais {valides}/{essais}")
    x = rng.normal(0.0025, 0.01, size=1000)
    d = stats.sharpe_deflate(x, 200, 1.0 / 1000)
    piege("B2 un vrai avantage reste reconnu après correction", d["dsr"] >= 0.95, f"DSR {d['dsr']:.4f} (Sharpe/jour {d['sharpe']:.3f})")
    faux = 0
    n_sim = 300
    for i in range(n_sim):
        e = rng.normal(0.0, 0.01, size=400)
        y = np.empty(400)
        y[0] = e[0]
        for t in range(1, 400):
            y[t] = 0.3 * y[t - 1] + e[t]                    # journées liées entre elles, moyenne vraie = 0
        faux += stats.borne_basse(y, n_tirages=600, graine=GRAINE + i) > 0
    piege("B3 la borne basse ne voit pas un gain là où il n'y en a pas", faux / n_sim <= 0.09,
          f"{100 * faux / n_sim:.1f} % de fausses alertes (niveau visé 5 %)")
    faux, vus = 0, 0
    for i in range(200):
        h = rng.normal(0.001, 0.01, size=400)
        faux += stats.comparaison_appariee(h + rng.normal(0.0, 0.004, size=400), h, n_tirages=600, graine=GRAINE + i)["au_dela_du_bruit"]
        vus += stats.comparaison_appariee(h + rng.normal(0.0008, 0.004, size=400), h, n_tirages=600, graine=GRAINE + i)["au_dela_du_bruit"]
    piege("B4 comparaison candidat / champion : le bruit ne passe pas, un vrai progrès passe", faux / 200 <= 0.16 and vus / 200 >= 0.9,
          f"faux progrès acceptés {100 * faux / 200:.1f} % (niveau 10 %), vrais progrès vus {100 * vus / 200:.1f} %")
    a = {"verdict": "OK", "score": 1.0, "gagnants_par_jour": 12.0}
    b = {"verdict": "OK", "score": 1.0, "gagnants_par_jour": 10.0}
    bruit = {"au_dela_du_bruit": False, "ecart_moyen": 0.0}
    ok = score.departager(a, b, bruit) == "a" and score.departager(b, a, bruit) == "b" \
        and score.departager({"verdict": "REJET"}, b, bruit) == "b" \
        and score.departager({"verdict": "OK", "score": 0.5, "gagnants_par_jour": 50.0}, b, {"au_dela_du_bruit": False, "ecart_moyen": -1e-4}) == "b"
    piege("B5 départage : à gain équivalent, plus de trades gagnants par jour ; jamais un score plus bas", ok, "règle du §3 appliquée")
    p = stats.p_valeur_temoin(1.0, np.full(200, 2.0))
    piege("B6 valeur p face au témoin", p == 1.0 and stats.p_valeur_temoin(3.0, np.full(200, 2.0)) < 0.01, f"p = {p}")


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
def _ordres_hasard(m: dict, n: int, tp: float, sl: float, duree: int, graine: int) -> dict:
    rng = np.random.default_rng(GRAINE + graine)
    b = barres.bougies_m1(m)
    fin = calendrier.fin_de_seance_us(b["t"])
    ok = (fin - b["t"] > 2 * 3600) & (b["t"] > m["sec"][0] + 3600)
    t = np.sort(rng.choice(b["t"][ok], size=n, replace=False))
    return {"t_dec": t, "sens": rng.choice(np.array([-1, 1]), size=n), "tp": np.full(n, tp), "sl": np.full(n, sl),
            "duree_max": np.full(n, duree), "t_limite": calendrier.fin_de_seance_us(t) - 600}


def _jouer(m: dict, o: dict, jours: np.ndarray, pm: dict, n_tirages: int = 100) -> tuple[dict, dict, dict]:
    """Simule, garde une seule position à la fois, calcule le score et le compare au témoin au hasard."""
    res = moteur.simuler(m, o, **pm)
    pris = moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), max_positions=1)
    o = {k: (v[pris] if isinstance(v, np.ndarray) else v) for k, v in o.items()}
    res = moteur.simuler(m, o, **pm)
    sc = score.calculer(moteur.vers_table(res, o), jours)
    tm = temoin.tirer(m, o, jours, n_tirages=n_tirages, parametres_moteur=pm)
    return o, sc, temoin.juger(sc, tm) | {"n_trades_temoin": float(np.nanmean(tm["n_trades"]))}


def gen_momentum(m: dict) -> dict:
    """Stratégie honnête : suit le sens de la dernière minute TERMINÉE."""
    b = barres.bougies_m1(m)
    t, c = b["t"], b["c"]
    suit = (t[1:] - t[:-1] == 60)
    mouv = np.zeros(t.shape[0])
    mouv[2:] = np.where(suit[1:] & suit[:-1], c[1:-1] - c[:-2], 0.0)       # minute k-1 contre minute k-2
    pris = (np.abs(mouv) > 0) & (np.arange(t.shape[0]) % 7 == 0)
    return {"t_dec": t[pris], "sens": np.sign(mouv[pris]).astype(np.int64)}


def gen_oracle(m: dict) -> dict:
    """Tricheuse : utilise la clôture de la minute qu'elle est en train d'ouvrir."""
    b = barres.bougies_m1(m)
    t, o, c = b["t"], b["o"], b["c"]
    mouv = c - o
    pris = (np.abs(mouv) > 0) & (np.arange(t.shape[0]) % 7 == 0)
    return {"t_dec": t[pris], "sens": np.sign(mouv[pris]).astype(np.int64)}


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


def pieges_hasard_et_futur() -> None:
    print("D. Le hasard et le futur (USTEC, deux mois de la zone de recherche)")
    m = marche.charger(SYMBOLE, DEBUT, FIN, motif="pieges")
    jours = marche.journees(m)
    pm = marche.parametres_moteur()
    spread = 0.8
    tous_rejetes, details = True, []
    for i, (tp, sl) in enumerate([(8, 8), (4, 20), (20, 6)]):
        o, sc, v = _jouer(m, _ordres_hasard(m, 3000, tp * spread, sl * spread, 1800, i), jours, pm)
        tous_rejetes &= sc.get("verdict") == "OK" and sc["score"] <= 0 and not v["bat_le_hasard"]
        details.append(f"objectif {tp}×spread stop {sl}×spread : {sc.get('verdict')}, score {sc.get('score')} pb/j, "
                       f"win rate {sc.get('win_rate')}, p témoin {v.get('p_valeur')}")
    piege("D1 des trades au hasard sont rejetés", tous_rejetes, " | ".join(details))
    o, sc, v = _jouer(m, _ordres_hasard(m, 3000, 1.5 * spread, 75 * spread, 3600, 10), jours, pm)
    piege("D2 objectif minuscule et stop immense : gros win rate, mais rejeté",
          sc["win_rate"] > 0.75 and sc["score"] < 0 and not v["bat_le_hasard"] and abs(v["avantage_win_rate"]) < 0.03,
          f"win rate {sc['win_rate']:.3f} (témoin {v['win_rate_temoin_moyen']:.3f}, équilibre {sc['win_rate_equilibre']:.3f}), score {sc['score']:.2f} pb/j")

    def avec_sorties(gen):
        def f(mm):
            o = gen(mm)
            n = o["t_dec"].shape[0]
            o.update({"tp": np.full(n, 6 * spread), "sl": np.full(n, 6 * spread), "duree_max": np.full(n, 300),
                      "t_limite": calendrier.fin_de_seance_us(o["t_dec"]) - 600})
            ok = o["t_limite"] - o["t_dec"] > 3600
            return {k: v[ok] for k, v in o.items()}
        return f

    court = {k: (v[: 20 * 86400] if isinstance(v, np.ndarray) else v) for k, v in m.items()}       # ~ 3 semaines cotées, pour aller vite
    ro = causalite.verifier(avec_sorties(gen_oracle), court)
    o, so, v = _jouer(m, avec_sorties(gen_oracle)(m), jours, pm)
    piege("D3 une stratégie qui lit le futur est détectée", ro["causal"] is False and so["score"] > 0,
          f"score apparent {so['score']:.1f} pb/j, win rate {so['win_rate']:.3f} ; test de causalité : {len(ro['ecarts'])} écart(s) sur {ro['n_coupes']} coupes")
    rh = causalite.verifier(avec_sorties(gen_momentum), court)
    piege("D4 une stratégie honnête n'est pas accusée à tort", rh["causal"] is True, f"{rh['n_lignes']} décisions, {len(rh['ecarts'])} écart")
    rv = causalite.verifier(gen_variables_futur, court, cle_temps="t")
    rv2 = causalite.verifier(gen_variables_honnetes, court, cle_temps="t")
    piege("D5 des variables calculées avec le futur sont détectées (et pas les honnêtes)", rv["causal"] is False and rv2["causal"] is True,
          f"variables tricheuses : {len(rv['ecarts'])} écart(s) ; variables honnêtes : {len(rv2['ecarts'])}")
    piege("D6 le témoin reconnaît un vrai avantage d'entrée (il n'est pas aveugle)", v["bat_le_hasard"] is True and v["avantage_win_rate"] > 0.05,
          f"p = {v['p_valeur']:.3f}, win rate {so['win_rate']:.3f} contre {v['win_rate_temoin_moyen']:.3f} au hasard")
    # le témoin garde les mêmes heures (à New York) et les mêmes sorties
    from outils.temps import secondes_ny
    rng = np.random.default_rng(GRAINE)
    tj = rng.integers(0, jours.shape[0], size=o["t_dec"].shape[0])
    from outils.temps import debut_journee, decalage_ny
    t_new = debut_journee(jours)[tj] + (o["t_dec"] - debut_journee(jour_de_seance(o["t_dec"])))
    t_new = t_new - (decalage_ny(t_new) - decalage_ny(debut_journee(jours)[tj]))
    memes_heures = np.array_equal(np.sort(secondes_ny(t_new)), np.sort(secondes_ny(o["t_dec"])))
    piege("D7 le témoin garde les mêmes heures de la journée", memes_heures and abs(v["n_trades_temoin"] / max(1, so["n_trades"]) - 1) < 0.1,
          f"heures identiques : {memes_heures} ; trades du témoin {v['n_trades_temoin']:.0f} contre {so['n_trades']}")


# ------------------------------------------------------------------ E. données scellées
def pieges_scelle() -> None:
    print("E. Les données scellées")
    for nom, d, f in [("E1 lecture de la zone scellée refusée", "2026-06-01", "2026-07-01"),
                      ("E2 lecture à cheval sur la zone scellée refusée", "2026-05-15", "2026-06-15")]:
        try:
            acces.charger_milieu(SYMBOLE, d, f, "piège")
            piege(nom, False, "la lecture a été acceptée")
        except scelle.AccesScelleRefuse as e:
            piege(nom, True, str(e)[:90])
    ds = scelle.debut_scelle()
    d0 = _dt.date(1970, 1, 1) + _dt.timedelta(days=ds // 86400)
    dehors = [f.name for f in (RACINE / "donnees" / "s1").glob("*/*.npz") if (int(f.name[:4]), int(f.name[5:7])) >= (d0.year, d0.month)]
    piege("E3 aucun fichier scellé dans les dossiers de recherche", not dehors, f"{len(dehors)} fichier(s) mal rangé(s)")
    vrai_registre = scelle.REGISTRE
    with tempfile.TemporaryDirectory() as tmp:
        scelle.REGISTRE = Path(tmp) / "registre.json"
        try:
            refus = 0
            try:
                scelle.ouvrir(5, "a" * 64, "essai hors étape 10")
            except scelle.AccesScelleRefuse:
                refus += 1
            try:
                scelle.ouvrir(10, "", "sans bot figé")
            except scelle.AccesScelleRefuse:
                refus += 1
            scelle.ouvrir(10, "a" * 64, "épreuve finale")
            scelle.verifier(ds, ds + 86400, "lecture pendant l'ouverture")
            scelle.refermer()
            try:
                scelle.ouvrir(10, "a" * 64, "deuxième fois")
            except scelle.AccesScelleRefuse:
                refus += 1
            try:
                scelle.verifier(ds, ds + 86400, "après usage")
            except scelle.AccesScelleRefuse:
                refus += 1
            piege("E4 ouverture seulement à l'étape 10, avec le bot figé, une seule fois", refus == 4 and scelle.lire_registre()["etat"] == "UTILISE",
                  f"{refus}/4 tentatives interdites refusées ; état final {scelle.lire_registre()['etat']}")
        finally:
            scelle.REGISTRE = vrai_registre


# ------------------------------------------------------------------ F. la machine à boucles
def _args(**k) -> types.SimpleNamespace:
    base = dict(etape=3, idee="x", famille="f", approche="a", pari="p", abandon="q", changement=None, sans_branche="piège",
                id=None, verdict=None, score_avant=None, score_apres=None, rapport=None, comparaison=None, lecon="l", essais=1,
                sharpe=None, idees_nees=None, premier=False)
    base.update(k)
    return types.SimpleNamespace(**base)


def pieges_boucle() -> None:
    print("F. La machine à boucles")
    sauve = (boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, boucle.RACINE)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        boucle.RACINE, boucle.DOSSIER = t, t / "boucles"
        boucle.JOURNAL, boucle.ETAT = boucle.DOSSIER / "journal.jsonl", boucle.DOSSIER / "etat.json"
        (t / "r.json").write_text("{}")
        try:
            def tour(famille, approche, verdict, **k):
                if boucle.cmd_ouvrir(_args(famille=famille, approche=approche)) != 0:
                    return "REFUS"
                nid = boucle.lire_journal()[-1]["id"]
                return boucle.cmd_fermer(_args(id=nid, verdict=verdict, rapport=None if verdict == "PANNE" else "r.json", **k))

            tour("ouverture", "orb 15 minutes", "RIEN DE MIEUX")
            tour("vwap", "retour vwap", "PANNE")
            tour("ouverture", "ORB 15 minutes", "BLOQUÉ")
            piege("F1 deux échecs identiques : la même approche est interdite", tour("ouverture", "orb 15 minutes", "RIEN DE MIEUX") == "REFUS",
                  "troisième essai refusé")
            ok = boucle.cmd_ouvrir(_args(famille="ouverture", approche="orb 15 minutes", changement="nouvelle source de données")) == 0
            boucle.cmd_fermer(_args(id=boucle.lire_journal()[-1]["id"], verdict="RIEN DE MIEUX", rapport="r.json"))
            piege("F2 une idée ratée ne revient que si quelque chose d'important a changé", ok, "accepté seulement avec --changement")
            piege("F3 plus de progrès : une autre famille d'idées est imposée",
                  tour("ouverture", "orb 30 minutes", "RIEN DE MIEUX") == "REFUS" and tour("vwap", "retour vwap 2", "RIEN DE MIEUX") == 0,
                  "famille « ouverture » refusée après 3 tours sans progrès, famille « vwap » acceptée")
            boucle.cmd_ouvrir(_args(famille="gaps", approche="gap du matin"))
            nid = boucle.lire_journal()[-1]["id"]
            sans_preuve = boucle.cmd_fermer(_args(id=nid, verdict="AMÉLIORÉ", rapport="r.json", premier=False)) != 0
            (t / "cmp.json").write_text(json.dumps({"juge": "outils/comparer.py", "decision": "champion"}))
            perdu = boucle.cmd_fermer(_args(id=nid, verdict="AMÉLIORÉ", rapport="r.json", comparaison="cmp.json")) != 0
            sans_rapport = boucle.cmd_fermer(_args(id=nid, verdict="RIEN DE MIEUX", rapport=None)) != 0
            introuvable = boucle.cmd_fermer(_args(id=nid, verdict="RIEN DE MIEUX", rapport="absent.json")) != 0
            (t / "cmp.json").write_text(json.dumps({"juge": "outils/comparer.py", "decision": "candidat"}))
            gagne = boucle.cmd_fermer(_args(id=nid, verdict="AMÉLIORÉ", rapport="r.json", comparaison="cmp.json", score_apres=2.0, essais=7)) == 0
            piege("F4 « AMÉLIORÉ » exige la comparaison du juge, et qu'elle donne le candidat gagnant", sans_preuve and perdu and gagne,
                  f"sans preuve refusé : {sans_preuve} ; comparaison perdue refusée : {perdu} ; comparaison gagnée acceptée : {gagne}")
            piege("F5 pas de verdict sans rapport réellement produit", sans_rapport and introuvable, "rapport absent ou introuvable : refusé")
            r = boucle.resume(3)
            piege("F6 une panne ne compte jamais comme une réussite", r["par_verdict"]["PANNE"] == 1 and r["par_verdict"]["AMÉLIORÉ"] == 1
                  and r["champions"]["3"]["tour"] == nid, f"verdicts : {r['par_verdict']}")
            c = boucle.compte_essais()
            piege("F7 tous les essais sont comptés, ratés compris", c["n_tours"] == 6 and c["n_essais"] - c["regards_controle"] == 12, f"{c['n_tours']} tours, {c['n_essais']} essais comptés")
        finally:
            boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, boucle.RACINE = sauve


# ------------------------------------------------------------------ G. empreintes, portes, verdict, stabilité, reproductibilité
def pieges_portes() -> None:
    print("G. Empreintes, portes, verdict final, stabilité, reproductibilité")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for j in empreintes.JUGES:
            (t / j).parent.mkdir(parents=True, exist_ok=True)
            src = RACINE / j
            (t / j).write_bytes(src.read_bytes() if src.exists() else b"x")
        reg = t / "docs" / "EMPREINTES.json"
        empreintes.geler("piège", racine=t, registre=reg)
        avant = empreintes.verifier(t, reg)["intacts"]
        with open(t / "outils" / "score.py", "a", encoding="utf-8") as f:
            f.write("\n# un petit arrangement\n")
        v = empreintes.verifier(t, reg)
        piege("G1 un juge modifié est vu par les empreintes", avant and not v["intacts"] and v["ecarts"] == ["outils/score.py"], f"écarts : {v['ecarts']}")
        try:
            empreintes.geler("x", racine=t, registre=reg, regel=True)
            regel_ok = False
        except SystemExit:
            regel_ok = True
        piege("G2 pas de regel sans motif écrit", regel_ok, "regel refusé avec un motif trop court")
    sauve = (boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, boucle.RACINE)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        boucle.RACINE, boucle.DOSSIER = t, t / "boucles"
        boucle.JOURNAL, boucle.ETAT = boucle.DOSSIER / "journal.jsonl", boucle.DOSSIER / "etat.json"
        try:
            r = porte.evaluer(3, racine=t)
            piege("G3 porte fermée quand les preuves manquent", not r["franchie"] and not any(x["ok"] for x in r["lignes"][:5]),
                  f"{sum(not x['ok'] for x in r['lignes'])} lignes fausses sur {len(r['lignes'])}")
            (t / "rapports" / "etape3").mkdir(parents=True)
            (t / "rapports" / "etape3" / "preuve.md").write_text("x")
            (t / "rapports" / "etape3" / "limite_atteinte.json").write_text(json.dumps(
                {"lignes": [x["ligne"] for x in r["lignes"]], "explication": "x" * 100, "preuves": ["rapports/etape3/preuve.md"]}))
            r2 = porte.evaluer(3, racine=t)
            piege("G4 « limite atteinte » refusée sans tentatives nombreuses, ni pour la reproductibilité ou les juges", not r2["franchie"],
                  "limite déclarée après zéro tour : refusée")
        finally:
            boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, boucle.RACINE = sauve
    bon = {"score": {"verdict": "OK", "score": 3.0, "gain_jour_moyen_pb": 6.0, "gain_jour_sans_1pct_meilleurs_trades_pb": 4.0,
                     "gain_jour_sans_5pct_meilleurs_jours_pb": 2.0, "raisons": []},
           "temoin": {"p_valeur": 0.001, "gain_strategie_pb": 6.0, "gain_temoin_q95_pb": 1.0, "gain_temoin_moyen_pb": -2.0, "n_tirages": 1000},
           "dsr": {"dsr": 0.99, "n_essais": 500}, "frais_durs": {"verdict": "OK", "score": 0.5},
           "voisins": {"ok": True, "n_voisins": 8, "part_voisins_qui_tiennent": 1.0}, "scelle": {"ouvertures": 1, "etat": "UTILISE"},
           "origine_trades": "testeur_mt5", "concordance_mt5": {"statut": "IDENTIQUE"}}
    v0 = verdict_final.calculer_verdict(bon)["verdict"]
    echecs = []
    for cle, mauvais in [("score", {**bon["score"], "score": -0.1}), ("temoin", {**bon["temoin"], "p_valeur": 0.2}),
                         ("dsr", {"dsr": 0.80, "n_essais": 500}), ("frais_durs", {"verdict": "OK", "score": -1.0}),
                         ("score", {**bon["score"], "gain_jour_sans_1pct_meilleurs_trades_pb": -0.5}),
                         ("score", {**bon["score"], "gain_jour_sans_5pct_meilleurs_jours_pb": -0.5}),
                         ("voisins", {"ok": False, "n_voisins": 8}), ("score", {**bon["score"], "verdict": "REJET", "raisons": ["martingale"]}),
                         ("scelle", {"ouvertures": 2, "etat": "UTILISE"}), ("origine_trades", "moteur_labo")]:
        echecs.append(verdict_final.calculer_verdict({**bon, cle: mauvais})["verdict"] == verdict_final.NON_VALIDE)
    att = verdict_final.calculer_verdict({**bon, "origine_trades": "moteur_labo",
                                          "concordance_mt5": {"statut": "NON_VERIFIE_DANS_MT5", "action_proprietaire": True}})
    piege("G5 verdict final : VALIDÉ seulement si les dix lignes sont vraies", v0 == verdict_final.VALIDE and all(echecs)
          and att["verdict"] == verdict_final.NON_VALIDE and att["en_attente_du_proprietaire"],
          f"tout bon : {v0} ; une ligne fausse à la fois : {sum(echecs)}/10 donnent NON VALIDÉ ; MT5 à faire par le propriétaire : {att['verdict']}")
    a = {"score": 1.23456789, "liste": [1, 2, {"x": 3.0}], "quand": "hier"}
    b = {"score": 1.23456789 * (1 + 1e-6), "liste": [1, 2, {"x": 3.0}], "quand": "aujourd'hui"}
    piege("G6 reproductibilité : un chiffre qui bouge d'un millionième est vu", len(reproduire.comparer_valeurs(a, b)) == 1
          and not reproduire.comparer_valeurs(a, {**a, "quand": "demain"}), "écart relatif de 1e-6 détecté ; date ignorée")
    rng = np.random.default_rng(GRAINE + 7)
    g = rng.normal(0.002, 0.01, size=1200)
    ctrl = rng.normal(0.002, 0.01, size=120)
    plateau = [{"parametre": "tp", "valeur_champion": 10, "valeur": v, "gains": list(g * f)} for v, f in ((8.5, 0.9), (11.5, 0.85))]
    pic = [{"parametre": "tp", "valeur_champion": 10, "valeur": v, "gains": list(g * f)} for v, f in ((8.5, 0.1), (11.5, -0.2))]
    s1 = stabilite.juger({"champion": list(g), "controle": list(ctrl), "voisins": plateau}, 5, noter_regard=False)
    s2 = stabilite.juger({"champion": list(g), "controle": list(ctrl), "voisins": pic}, 5, noter_regard=False)
    g3 = g.copy()
    g3[:200] -= 0.02                                         # une période qui efface tout
    s3 = stabilite.juger({"champion": list(g3), "controle": list(ctrl), "voisins": plateau}, 5, noter_regard=False)
    s4 = stabilite.juger({"champion": list(g), "controle": list(-np.abs(ctrl)), "voisins": plateau}, 5, noter_regard=False)
    s5 = stabilite.juger({"champion": list(g), "controle": list(ctrl), "voisins":
                          [{"parametre": "tp", "valeur_champion": 10, "valeur": 10.01, "gains": list(g)}]}, 5, noter_regard=False)
    piege("G7 stabilité : un pic isolé, une période qui efface tout ou une zone de contrôle perdante sont refusés",
          s1["stable"] and not s2["stable"] and not s3["stable"] and not s4["stable"] and not s5["stable"],
          f"plateau {s1['stable']} ; pic {s2['stable']} ; mauvaise période {s3['stable']} ; contrôle perdant {s4['stable']} ; faux voisin {s5['stable']}")
    tr, jours = table(800, 30, wr=0.55)
    c1 = comparer.comparer(tr, tr.copy(), jours)
    tr2, _ = table(800, 30, wr=0.55)
    tr2["fraction"] = 2.0
    perd = (tr2["sens"] * (tr2["prix_sortie"] - tr2["prix_entree"])).to_numpy() < 0
    tr3 = tr.copy()
    tr3.loc[perd & (np.arange(len(tr3)) % 2 == 0), "prix_sortie"] = tr3["prix_entree"]      # un vrai progrès : la moitié des pertes évitées
    c3 = comparer.comparer(tr3, tr, jours)
    tr4 = tr.copy()
    tr4["sl_initial"] = np.nan
    c4 = comparer.comparer(tr4, tr, jours)
    piege("G8 comparaison : l'identique ne gagne pas, la triche est rejetée, un vrai progrès gagne",
          c1["decision"] == "champion" and c3["decision"] == "candidat" and c4["decision"] == "champion",
          f"identique → {c1['decision']} ; progrès → {c3['decision']} ; sans stop → {c4['decision']}")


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


def main() -> int:
    pieges_score()
    pieges_stats()
    pieges_moteur()
    pieges_hasard_et_futur()
    pieges_scelle()
    pieges_boucle()
    pieges_portes()
    pieges_cotation()
    rates = [p["nom"] for p in PIEGES if not p["attrape"]]
    res = {"juge": "outils/tests_pieges.py", "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "n_pieges": len(PIEGES), "n_attrapes": len(PIEGES) - len(rates), "tous_attrapes": not rates, "rates": rates,
           "empreinte_juges": empreintes.empreinte_globale(), "pieges": PIEGES}
    out = RACINE / "rapports" / "etape1" / "pieges.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{res['n_attrapes']}/{res['n_pieges']} pièges attrapés." + ("" if not rates else " RATÉS : " + ", ".join(rates)))
    return 0 if not rates else 1


if __name__ == "__main__":
    sys.exit(main())
