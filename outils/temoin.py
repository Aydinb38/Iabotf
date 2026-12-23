"""JUGE — les témoins au hasard : mêmes heures, mêmes sorties, mêmes tailles, mêmes frais, entrées tirées au sort.

Pour chaque ordre de la stratégie, on garde l'heure locale de la place de l'indice (à la seconde près), l'objectif,
le stop, la durée maximale et la taille ; on tire au sort la JOURNÉE où il est placé (toutes les décisions d'une même
journée d'origine partent ensemble vers une même journée tirée, pour garder leur enchaînement). Deux témoins :

  « jour_et_sens »   la journée ET le sens (pile ou face) sont tirés : la stratégie n'a aucun talent du tout ;
  « jour_seul »      le sens de chaque ordre est gardé, seule la journée est tirée : une stratégie qui achète
                     toujours dans un marché qui monte ne bat pas ce témoin-là, alors qu'elle battrait le premier.

Les ordres tirés sont rejoués dans le même moteur, avec les mêmes coûts, et notés par le même juge du score.
Le témoin obéit aux mêmes règles d'admission que la stratégie (labo.marche.limites) : un ordre tombé à une heure où,
ce jour-là, le courtier est fermé ou la source cesse de coter avant la fin du trade n'est pas envoyé (leur nombre est
rapporté), et l'heure limite de sortie est celle du jour tiré.

    valeur p = part des témoins qui font au moins aussi bien que la stratégie (la plus grande des deux témoins).

Ordres et trades : le juge du score réunit en un trade les ordres simultanés de même sens, et ceux d'un témoin se chevauchent.
« ordres_moyens » se compare donc aux ordres de la stratégie ; « trades_moyens » ne se compare à rien.

Une stratégie n'a de mérite que si elle bat nettement les DEUX témoins : un objectif minuscule avec un stop immense
donne un win rate énorme au témoin aussi.

LES ENTRÉES VONT ENSEMBLE. Le juge rejoue lui-même les décisions dans le moteur (`lier`) : il exige la liste d'ordres de
la stratégie, ordre par ordre, et que chaque décision donnée ait été exécutée. Un fichier gonflé de décisions jamais
prises (le témoin paierait leurs spreads) ou un faux objectif est donc refusé.

ESSAIS MULTIPLES. La meilleure de N variantes sans talent ressemble à une bonne stratégie : le seuil de 1 % est corrigé
du nombre de variantes essayées à l'étape (Šidák, `n_variantes` ; la commande le lit dans outils/essais.py). Quand le
seuil corrigé est plus petit que la plus petite valeur p que les tirages peuvent donner, il faut à la fois qu'AUCUN
tirage ne fasse aussi bien et que la valeur p calculée sur la forme des tirages (`p_calculee`) passe le seuil corrigé.
Mesuré (rapports/etape1/corrections/pieces.md) : la meilleure de 100 stratégies au hasard passait 42 fois sur 100 ;
elle passe moins de 1 fois sur 100 (1,4 avec des journées à queues très épaisses).

TIRAGES. Le juge tire lui-même les témoins, avec des graines figées écrites dans le rapport ; aucune option ne lit des
tirages dans un fichier. `juger` note « tirages_du_juge » : faux si on lui donne autre chose que la sortie de `tirer`.

MÉMOIRE. Le marché est lu mois par mois : le résultat est exactement celui d'une lecture d'un seul tenant (piège I3).

    python outils/temoin.py --symbole USTEC --periode 2021-01-01 2025-12-01 --decisions d.npz --table t.parquet \
           --etape 4 --sortie rapports/etape4/temoin.json
    --periodes f.json      plusieurs périodes ([["début", "fin"], ...]) au lieu de --periode
    --decisions d.npz      t_dec, sens, tp, sl, duree_max, fraction [, t_limite] — les décisions réellement prises
    --table t.parquet      leurs ordres exécutés (la liste d'ordres du champion)
    --tirages N            tirages par témoin (au moins 200)
    --variantes N          nombre de variantes essayées, s'il dépasse celui du compteur (jamais moins que le compteur)
    --regard-controle "…"  motif du regard si la période touche la zone de contrôle
Code retour : 0 si la stratégie bat le hasard, 1 sinon (entrée illisible ou incohérente comprise : raison écrite).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import special

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import moteur  # noqa: E402
from outils import score, stats  # noqa: E402
from outils.temps import debut_journee as _debut_journee, decalage_local, decalage_ny, jour_de_seance  # noqa: E402

MODES = ("jour_et_sens", "jour_seul")
SEUIL_P = 0.01
N_TIRAGES_MIN = 200
PART_TIRAGES_VALIDES = 0.80
LIGNES_PAR_LOT = 8_000_000  # ordres tirés gardés en même temps (mémoire) : le nombre de lots ne change pas le résultat
COLONNES_GARDEES = list(score.COLONNES)      # tout ce que le juge du score exige d'une liste d'ordres
JOURS_DE_SUITE = 7          # jours lus après chaque mois : tout ordre finit avec sa séance, ou à la reprise d'un arrêt (4,59 jours au pire)


class Tirages(dict):
    """Sortie de `tirer`. Une copie, ou des tirages relus d'un fichier, est un dictionnaire ordinaire : `juger` le voit."""


def fuseau_de(marche: dict) -> str:
    """Fuseau de la place de l'indice (séance principale du modèle de coûts) ; New York si le marché n'a pas de nom."""
    sym = marche.get("symbole")
    if sym is None:
        return "NY"
    from labo import couts
    c = couts.config()
    return c["seances_principales"][c["symboles"][sym]["seance"]]["fuseau"]


def replacer(t_dec: np.ndarray, debut_cible: np.ndarray, fuseau: str) -> np.ndarray:
    """Instant de la journée tirée qui tombe à la même heure locale (fuseau de la place) que `t_dec` dans sa journée."""
    t_dec = np.asarray(t_dec, dtype=np.int64)
    position = t_dec - _debut_journee(jour_de_seance(t_dec))          # secondes depuis 17:00 à New York
    approx = np.asarray(debut_cible, dtype=np.int64) + position
    ecart_avant = decalage_local(fuseau, t_dec) - decalage_ny(t_dec)
    ecart_apres = decalage_local(fuseau, approx) - decalage_ny(approx)
    return approx - (ecart_apres - ecart_avant)


# ------------------------------------------------------------------ les décisions sont-elles celles de la liste d'ordres ?

def _periodes(periode) -> list[tuple]:
    return [tuple(periode)] if isinstance(periode[0], str) else [tuple(x) for x in periode]


def _blocs_du_marche(symbole: str, periodes: list[tuple], scenario: str, motif: str, regard):
    """Marché mois par mois : rend (début, fin, lecture) ; début = None pour le premier mois, fin = None pour le dernier.
    `lecture()` charge le mois et les quelques jours qui suivent, pour finir les positions de ses dernières heures."""
    from labo import marche as _marche
    from outils import rejouer_ticks
    fin = max(b for _, b in periodes)
    blocs = rejouer_ticks._blocs(min(a for a, _ in periodes), fin)
    for i, x in enumerate(blocs):
        def lecture(x=x):
            return _marche.charger(symbole, x["iso_a"], rejouer_ticks._fin_de_bloc(x, fin, JOURS_DE_SUITE), scenario=scenario, motif=motif, regard_controle=regard)
        yield (None if i == 0 else x["d"]), (None if i == len(blocs) - 1 else x["f"]), lecture


def _dans(t: np.ndarray, d, f) -> np.ndarray:
    return (np.ones(t.shape[0], bool) if d is None else t >= d) & (np.ones(t.shape[0], bool) if f is None else t < f)


def rejouer_listes(symbole: str, periode, listes: dict, *, scenario: str = "base", motif: str = "rejeu des décisions",
                   regard_controle: tuple | None = None) -> tuple[dict, np.ndarray]:
    """Rejoue des décisions dans le moteur, mois par mois (chaque mois n'est lu qu'une fois pour toutes les listes).

    listes : {nom: (ordres, fraction)} (outils/rejouer_ticks.lire_decisions). Rend ({nom: (table, décisions non
    exécutées, heures limites différentes de celles du laboratoire)}, journées de séance cotées de la période)."""
    from labo import marche as _marche
    pm = _marche.parametres_moteur()
    morceaux = {nom: [] for nom in listes}
    compte = {nom: [0, 0] for nom in listes}
    secondes: dict[int, int] = {}
    for d, f, lecture in _blocs_du_marche(symbole, _periodes(periode), scenario, motif, regard_controle):
        m = lecture()
        u, n = np.unique(jour_de_seance(m["sec"][_dans(m["sec"], d, f)]), return_counts=True)
        for j, k in zip(u, n):
            secondes[int(j)] = secondes.get(int(j), 0) + int(k)
        for nom, (o, frac) in listes.items():
            g = np.flatnonzero(_dans(o["t_dec"], d, f))
            if g.shape[0] == 0:
                continue
            x = {k: v[g] for k, v in o.items()}
            lim = _marche.limites(m, x["t_dec"], symbole)["t_limite"]
            if "t_limite" in x:
                compte[nom][1] += int((x["t_limite"] != lim).sum())
            x["t_limite"] = lim
            r = moteur.simuler(m, x, **pm)
            compte[nom][0] += int((r["etat"] == 0).sum())
            morceaux[nom].append(moteur.vers_table(r, x, fraction=np.asarray(frac)[g], groupe=g, sec=m["sec"]))
    vide = pd.DataFrame(columns=["t_dec", *COLONNES_GARDEES, "tp"])
    tables = {nom: (pd.concat(x, ignore_index=True) if x else vide, *compte[nom]) for nom, x in morceaux.items()}
    return tables, np.array(sorted(j for j, k in secondes.items() if k >= 3600), dtype=np.int64)


def _defaut_des_decisions(o: dict, fraction: np.ndarray, periodes: list[tuple]) -> str | None:
    from labo.donnees import acces
    if o["t_dec"].shape[0] == 0:
        return "aucune décision"
    if not np.isin(o["sens"], (-1, 1)).all():
        return "sens autre que +1 ou −1"
    for nom, x in (("tp", o["tp"]), ("sl", o["sl"]), ("fraction", fraction)):
        if not (np.isfinite(x).all() and (x > 0).all()):
            return f"« {nom} » absent, nul, négatif ou non fini"
    if (o["duree_max"] < 0).any():
        return "« duree_max » négative"
    dedans = np.zeros(o["t_dec"].shape[0], bool)
    for a, b in periodes:
        dedans |= (o["t_dec"] >= acces._s(a)) & (o["t_dec"] < acces._s(b))
    return None if dedans.all() else f"{int((~dedans).sum())} décisions en dehors de la période jugée"


def _meme_objectif(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    cles = ["t_dec", "sens", "t_entree", "prix_entree"]
    x = a.sort_values(cles, kind="stable")["tp"].to_numpy(np.float64)
    y = b.sort_values(cles, kind="stable")["tp"].to_numpy(np.float64)
    return bool(np.all((np.isnan(x) & np.isnan(y)) | (np.abs(x - y) <= 1e-9 * np.maximum(1.0, np.abs(x)))))


def lier(symbole: str, periode, listes: dict, *, scenario: str = "base", motif: str = "rejeu des décisions",
         regard_controle: tuple | None = None) -> tuple[dict, np.ndarray]:
    """Prouve que des décisions donnent bien des listes d'ordres. listes : {nom: (ordres, fraction, table)}.

    Rend ({nom: refus en clair, ou None si tout va ensemble}, journées cotées). Exigé : mêmes ordres (instants, prix,
    tailles, stops, objectifs) en rejouant les décisions, chaque décision exécutée, heure limite du laboratoire."""
    from outils import rejouer_ticks
    periodes = _periodes(periode)
    refus = {nom: _defaut_des_decisions(o, fr, periodes) for nom, (o, fr, _) in listes.items()}
    a_jouer = {nom: (o, fr) for nom, (o, fr, _) in listes.items() if refus[nom] is None}
    tables, jours = rejouer_listes(symbole, periodes, a_jouer, scenario=scenario, motif=motif, regard_controle=regard_controle)
    for nom, (refaite, non_executees, limites_changees) in tables.items():
        table = listes[nom][2]
        meme, detail = rejouer_ticks.meme_liste(refaite, table)
        if not meme:
            refus[nom] = "les décisions données ne redonnent pas la liste d'ordres : " + detail
        elif non_executees:
            refus[nom] = f"{non_executees} décisions données n'ont pas été exécutées : ne donner que les décisions prises"
        elif limites_changees:
            refus[nom] = f"heure limite différente de celle du laboratoire sur {limites_changees} décisions"
        elif "tp" not in table.columns or not _meme_objectif(refaite, table):
            refus[nom] = "les objectifs des décisions ne sont pas ceux de la liste d'ordres (colonne « tp »)"
    return refus, jours


# ------------------------------------------------------------------ tirages

def _preparer(marche_nomme: bool, ordres: dict, jours: np.ndarray, fraction, n_tirages: int, graine: int, mode: str) -> dict:
    """Tire au sort, pour chaque tirage, la journée d'arrivée de chaque journée d'origine et le sens de chaque ordre."""
    rng = np.random.default_rng(graine)
    t_dec = np.asarray(ordres["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]

    def col(nom, typ):
        return np.broadcast_to(np.asarray(ordres[nom], dtype=typ), (n,))

    p = {"mode": mode, "graine": int(graine), "n": n, "t_dec": t_dec, "frac": fraction, "n_tirages": int(n_tirages),
         "colonnes": {"tp": col("tp", np.float64), "sl": col("sl", np.float64)}}
    if "duree_max" in ordres:
        p["colonnes"]["duree_max"] = col("duree_max", np.int64)
    if not marche_nomme and "t_limite" in ordres:
        p["ecart_limite"] = col("t_limite", np.int64) - t_dec
    j0, p["inv"] = np.unique(jour_de_seance(t_dec), return_inverse=True)
    sens0 = col("sens", np.int64)
    p["cibles"], p["sens"] = [], []
    for _ in range(n_tirages):
        if j0.shape[0] <= jours.shape[0]:
            p["cibles"].append(rng.permutation(jours.shape[0])[:j0.shape[0]])      # chaque journée d'origine part vers une journée différente
        else:
            p["cibles"].append(rng.integers(0, jours.shape[0], size=j0.shape[0]))
        p["sens"].append(rng.choice(np.array([-1, 1]), size=n).astype(np.int8) if mode == "jour_et_sens" else sens0)
    return p


def _ordres_du_tirage(p: dict, b: int, debut_jours: np.ndarray, fuseau: str) -> tuple[dict, np.ndarray]:
    """Ordres du tirage `b`, dans l'ordre du temps, et leurs tailles."""
    t_new = replacer(p["t_dec"], debut_jours[p["cibles"][b][p["inv"]]], fuseau)
    ordre = np.argsort(t_new, kind="stable")
    o = {"t_dec": t_new[ordre], "sens": p["sens"][b][ordre].astype(np.int64)} | {k: v[ordre] for k, v in p["colonnes"].items()}
    if "ecart_limite" in p:
        o["t_limite"] = (t_new + p["ecart_limite"])[ordre]
    return o, p["frac"][ordre]


def _jouer(marche: dict, o: dict, frac: np.ndarray, parametres_moteur: dict, marche_verifie: bool = False) -> tuple[pd.DataFrame, int]:
    """Joue des ordres tirés sur un morceau de marché : rend leur table et le nombre d'ordres non admis."""
    hors = 0
    if "symbole" in marche:
        # marché du laboratoire : mêmes règles d'admission et même heure limite que pour la stratégie
        from labo import marche as _marche
        lim = _marche.limites(marche, o["t_dec"], marche["symbole"])
        admis = lim["admis"](o["duree_max"] if "duree_max" in o else 0)
        hors = int((~admis).sum())
        o = {k: v[admis] for k, v in o.items()}
        o["t_limite"] = lim["t_limite"][admis]
        frac = frac[admis]
    res = moteur.simuler(marche, o, sans_limite="t_limite" not in o, marche_verifie=marche_verifie, **parametres_moteur)
    # pas de marques « silence » ici : elles n'excusent rien au juge des interdits, qui ne lit pas les listes des témoins
    return moteur.vers_table(res, o, fraction=frac)[COLONNES_GARDEES], hors


def _tirer_sur(blocs, fuseau: str, jours: np.ndarray, preparations: list[dict], parametres_moteur: dict, periode, regard=None) -> list[Tirages]:
    """Joue et note tous les tirages préparés. `blocs()` rend le marché par morceaux (début, fin, lecture) : chaque
    ordre est joué sur le morceau de son instant de décision. « refus » : raisons du juge du score pour les tirages qu'il
    n'a pas voulu noter, et leur nombre."""
    debut_jours = _debut_journee(jours)
    sorties = [{k: np.full(p["n_tirages"], np.nan) for k in ("scores", "croissances_pb", "win_rates", "gains_moyens_pb")}
               | {k: np.zeros(p["n_tirages"]) for k in ("n_trades", "n_ordres", "n_hors_fenetre")} | {"refus": {}} for p in preparations]
    a_faire = [(i, b) for i, p in enumerate(preparations) for b in range(p["n_tirages"])]
    par_lot = max(1, LIGNES_PAR_LOT // max(1, max(p["n"] for p in preparations)))
    for debut_lot in range(0, len(a_faire), par_lot):
        lot = a_faire[debut_lot:debut_lot + par_lot]
        ordres = [_ordres_du_tirage(preparations[i], b, debut_jours, fuseau) for i, b in lot]
        tables: list[list] = [[] for _ in lot]
        for d, f, lecture in blocs():
            m = lecture()
            moteur.exiger_marche(m)                              # une fois par morceau, pas à chaque tirage
            for q, (o, frac) in enumerate(ordres):
                x0 = 0 if d is None else int(np.searchsorted(o["t_dec"], d, side="left"))
                x1 = o["t_dec"].shape[0] if f is None else int(np.searchsorted(o["t_dec"], f, side="left"))
                if x1 > x0:
                    tab, hors = _jouer(m, {k: v[x0:x1] for k, v in o.items()}, frac[x0:x1], parametres_moteur, marche_verifie=True)
                    tables[q].append(tab)
                    sorties[lot[q][0]]["n_hors_fenetre"][lot[q][1]] += hors
            del m
        for q, (i, b) in enumerate(lot):
            morceaux = [t for t in tables[q] if len(t)] or tables[q][:1]
            tab = morceaux[0] if len(morceaux) == 1 else pd.concat(morceaux, ignore_index=True)
            tables[q] = []
            # un témoin n'est pas un candidat : ni contrôle des interdits ni plafond de levier (ses ordres peuvent se chevaucher)
            sc = score.calculer(tab, periode, controle_interdits=False, levier_max=float("inf"), regard_controle=regard)
            r = sorties[i]
            r["n_ordres"][b] = len(tab)
            if sc.get("verdict") not in ("OK", "TROP_COURT"):
                raison = str((sc.get("raisons") or [sc.get("verdict")])[0])[:160]
                r["refus"][raison] = r["refus"].get(raison, 0) + 1
            else:
                r["scores"][b] = sc["score"] if sc.get("score") is not None else sc.get("score_indicatif", np.nan)
                r["croissances_pb"][b] = sc.get("croissance_jour_pb", np.nan)
                r["win_rates"][b] = sc.get("win_rate", np.nan)
                r["gains_moyens_pb"][b] = sc.get("gain_jour_moyen_pb", np.nan)
                r["n_trades"][b] = sc.get("n_trades", 0)
    return [Tirages({"mode": p["mode"], **r, "n_tirages": p["n_tirages"], "fuseau": fuseau, "graine": p["graine"]})
            for p, r in zip(preparations, sorties)]


def tirer(marche: dict, ordres: dict, jours: np.ndarray, *, fraction, parametres_moteur: dict, periode,
          n_tirages: int = N_TIRAGES_MIN, graine: int = stats.GRAINE, mode: str = "jour_et_sens", table=None) -> Tirages:
    """Rejoue les ordres avec des entrées au hasard, sur un marché tenu en entier en mémoire.

    ordres            : ceux réellement pris par la stratégie (t_dec, sens, tp, sl, duree_max, t_limite facultatif) ;
    jours             : journées de séance où l'on peut tirer (celles présentes dans les données) ;
    fraction          : taille de chaque ordre (obligatoire : un nombre, ou une valeur par ordre) ;
    parametres_moteur : réglages du moteur de la stratégie (obligatoire : labo.marche.parametres_moteur()) ;
    periode           : période du juge du score, la même que pour la stratégie ;
    table             : table des ordres exécutés de la stratégie : les tailles données sont vérifiées contre elle, et
                        chaque décision donnée doit y avoir son ordre (aucune décision fantôme).
    """
    if mode not in MODES:
        raise ValueError(f"mode inconnu : {mode}")
    if not isinstance(parametres_moteur, dict) or not {"gliss_marche", "dist_min"} <= set(parametres_moteur):
        raise ValueError("temoin.tirer : parametres_moteur doit donner gliss_marche et dist_min (ceux de la stratégie)")
    t_dec = np.asarray(ordres["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]
    sens0 = np.broadcast_to(np.asarray(ordres["sens"], dtype=np.int64), (n,))
    jours = np.unique(np.asarray(jours, dtype=np.int64))
    frac = np.broadcast_to(np.asarray(fraction, dtype=np.float64), (n,))
    if not (np.isfinite(frac).all() and (frac > 0).all()):
        raise ValueError("temoin.tirer : tailles absentes, nulles ou non finies")
    if table is not None and len(table):
        if "t_dec" not in table.columns:
            raise ValueError("temoin.tirer : la table de la stratégie doit avoir la colonne t_dec")
        if n != len(table):
            raise ValueError(f"temoin.tirer : {n} décisions pour {len(table)} ordres dans la table de la stratégie "
                             "(ne donner que les décisions prises)")
        tt, ss, ff = (table[c].to_numpy(x) for c, x in (("t_dec", np.int64), ("sens", np.int64), ("fraction", np.float64)))
        i, j = np.lexsort((frac, sens0, t_dec)), np.lexsort((ff, ss, tt))
        if not (np.array_equal(t_dec[i], tt[j]) and np.array_equal(sens0[i], ss[j])
                and np.all(np.abs(frac[i] - ff[j]) <= 1e-9 * np.maximum(1.0, np.abs(ff[j])))):
            raise ValueError("temoin.tirer : les ordres ou les tailles donnés ne sont pas ceux de la table de la stratégie")
    p = _preparer("symbole" in marche, ordres, jours, frac, int(n_tirages), graine, mode)
    return _tirer_sur(lambda: [(None, None, lambda: marche)], fuseau_de(marche), jours, [p], parametres_moteur, periode)[0]


# ------------------------------------------------------------------ verdict

def p_calculee(c: float, v: np.ndarray) -> float:
    """Valeur p calculée sur la forme des tirages `v` (quand le seuil est trop petit pour être lu dans leur rang).

    La plus grande de deux queues de distribution pour l'écart réduit z = (c − moyenne) / (écart-type × √(1 + 1/n)) :
    Student à n − 1 degrés de liberté, et loi gamma de même asymétrie que les tirages (Pearson III), l'asymétrie étant
    majorée d'une erreur type √(6/n) — un objectif lointain et un stop serré donnent une queue droite épaisse que la
    loi de Student ne voit pas (12 % d'erreurs pour 2 000 variantes)."""
    v = np.asarray(v, dtype=np.float64)
    n = v.shape[0]
    s = float(v.std(ddof=1)) if n >= 3 else 0.0
    if not (s > 0 and math.isfinite(s) and math.isfinite(c)):
        return 1.0
    z = (c - float(v.mean())) / (s * math.sqrt(1.0 + 1.0 / n))
    asym = max(1e-3, float(((v - v.mean()) ** 3).mean() / v.std() ** 3) + math.sqrt(6.0 / n))
    k = 4.0 / asym ** 2
    return float(max(special.stdtr(n - 1, -z), special.gammaincc(k, max(0.0, z + 2.0 / asym) * 2.0 / asym)))


def _un_temoin(c: float, t: dict, seuil: float = SEUIL_P) -> dict:
    v = np.asarray(t["croissances_pb"], dtype=np.float64)
    v = v[np.isfinite(v)]
    valide = bool(t["n_tirages"] >= N_TIRAGES_MIN and v.shape[0] >= PART_TIRAGES_VALIDES * t["n_tirages"])
    if v.shape[0] == 0:
        return {"mode": t.get("mode"), "valide": False, "p_valeur": 1.0, "n_tirages": 0, "bat": False, "refus_du_score": dict(t.get("refus") or {})}
    p = stats.p_valeur_temoin(c, v)
    hors_de_portee = bool(1.0 / (1.0 + v.shape[0]) >= seuil)
    pc = p_calculee(c, v)
    bat = bool(not (v >= c).any() and pc < seuil) if hors_de_portee else bool(p < seuil)
    return {"mode": t.get("mode"), "valide": valide, "p_valeur": p, "p_calculee": pc, "seuil_hors_de_portee_des_tirages": hors_de_portee,
            "bat": bat, "graine": t.get("graine"),
            "croissance_moyenne_pb": float(v.mean()), "croissance_q95_pb": float(np.quantile(v, 0.95)),
            "croissance_max_pb": float(v.max()), "win_rate_moyen": float(np.nanmean(t["win_rates"])),
            "trades_moyens": float(np.mean(t["n_trades"])), "ordres_moyens": float(np.mean(t["n_ordres"])) if "n_ordres" in t else None,
            "refus_du_score": dict(t.get("refus") or {}), "ordres_hors_fenetre_moyens": float(np.mean(t["n_hors_fenetre"])),
            "n_tirages": int(v.shape[0])}


def _nombre_de_variantes(n) -> int:
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 1:
        raise ValueError(f"témoin : nombre de variantes invalide ({n!r}) ; il faut un entier d'au moins 1")
    return int(n)


def juger(score_strategie: dict, temoin_sens: dict, temoin_jour: dict, n_variantes: int = 1) -> dict:
    """Compare la stratégie aux deux témoins (« jour_et_sens » puis « jour_seul ») : elle doit battre les deux.

    n_variantes : nombre de variantes parmi lesquelles la stratégie a été choisie ; le seuil est corrigé (Šidák)."""
    n_variantes = _nombre_de_variantes(n_variantes)
    seuil = float(-math.expm1(math.log1p(-SEUIL_P) / n_variantes))
    s = score_strategie.get("score")
    c = score_strategie.get("croissance_jour_pb")
    if temoin_sens.get("mode") != "jour_et_sens" or temoin_jour.get("mode") != "jour_seul":
        return {"bat_le_hasard": False, "p_valeur": 1.0, "raison": "il faut les deux témoins : jour_et_sens et jour_seul"}
    try:
        s_ok = s is not None and np.isfinite(float(s)) and c is not None and np.isfinite(float(c))
    except (TypeError, ValueError):
        s_ok = False
    if score_strategie.get("verdict") != "OK" or not s_ok:
        return {"bat_le_hasard": False, "p_valeur": 1.0, "raison": "score de la stratégie absent, refusé ou non fini"}
    a, b = _un_temoin(float(c), temoin_sens, seuil), _un_temoin(float(c), temoin_jour, seuil)
    p = max(a["p_valeur"], b["p_valeur"])
    q95 = max(a.get("croissance_q95_pb", np.inf), b.get("croissance_q95_pb", np.inf))
    valides = a["valide"] and b["valide"]
    raison = {} if valides else {"raison": f"témoins non valides : {a['n_tirages']} et {b['n_tirages']} tirages notés (au moins {N_TIRAGES_MIN} demandés, "
                                           f"{PART_TIRAGES_VALIDES:.0%} notés) ; refus du juge du score : {a['refus_du_score'] | b['refus_du_score']}"[:500]}
    return raison | {
        "bat_le_hasard": bool(valides and a["bat"] and b["bat"] and p < SEUIL_P and float(s) > 0 and float(c) > q95),
        "p_valeur": float(p),
        "p_calculee": max(a.get("p_calculee", 1.0), b.get("p_calculee", 1.0)),
        "n_variantes": n_variantes, "seuil": SEUIL_P, "seuil_corrige": seuil,
        "tirages_du_juge": isinstance(temoin_sens, Tirages) and isinstance(temoin_jour, Tirages),
        "temoins_valides": bool(valides),
        "gain_strategie_pb": float(c),
        "gain_temoin_moyen_pb": max(a.get("croissance_moyenne_pb", np.nan), b.get("croissance_moyenne_pb", np.nan)),
        "gain_temoin_q95_pb": float(q95),
        "ordres_strategie": score_strategie.get("n_ordres"), "trades_strategie": score_strategie.get("n_trades"),
        "win_rate_strategie": score_strategie.get("win_rate"),
        "win_rate_temoin_moyen": a.get("win_rate_moyen"),
        "avantage_win_rate": (score_strategie.get("win_rate") or 0.0) - (a.get("win_rate_moyen") or 0.0),
        "n_tirages": int(min(a["n_tirages"], b["n_tirages"])),
        "jour_et_sens": a, "jour_seul": b,
    }


def juger_fichiers(symbole: str, periode, decisions: Path, table: Path, n_tirages: int = N_TIRAGES_MIN,
                   regard_controle: tuple | None = None, scenario: str = "base", *, n_variantes: int, variantes_d_origine: int = 0) -> dict:
    """Prouve que les décisions donnent la liste d'ordres, tire les deux témoins (graines figées) et juge.

    `n_variantes` : celles de l'étape ; `variantes_d_origine` : celles des étapes d'avant où cette liste a été choisie
    (outils/essais.py, `variantes_d_origine`). Le seuil est corrigé de leur somme, écrite « n_variantes » dans le rapport.
    Déterministe : mêmes fichiers, même période, mêmes `n_tirages`, `n_variantes` et `scenario` (tous écrits dans le
    rapport) → même rapport. Une entrée illisible ou incohérente donne un refus avec sa raison, jamais une erreur."""
    res = {"juge": "outils/temoin.py", "bat_le_hasard": False, "p_valeur": 1.0, "symbole": symbole, "scenario": scenario,
           "indice": None, "levier_max": None,
           "n_tirages_demandes": n_tirages, "n_variantes": n_variantes, "variantes_d_origine": variantes_d_origine,
           "graines": {"jour_et_sens": stats.GRAINE, "jour_seul": stats.GRAINE + 1}}
    try:
        from outils import rejouer_ticks
        if isinstance(variantes_d_origine, bool) or not isinstance(variantes_d_origine, int) or variantes_d_origine < 0:
            raise ValueError(f"variantes_d_origine : un entier positif ou nul est attendu, pas {variantes_d_origine!r}")
        n_variantes = _nombre_de_variantes(n_variantes) + variantes_d_origine
        with rejouer_ticks.un_seul_regard():                  # chaque tirage repasse la même période au gardien
            return res | _juger_fichiers(symbole, periode, Path(decisions), Path(table), int(n_tirages), regard_controle, scenario, n_variantes)
    except Exception as e:                                    # pièce absente, illisible ou lecture refusée : refus écrit
        return res | {"raison": f"entrée refusée : {type(e).__name__} : {e}"[:500]}


def _juger_fichiers(symbole, periode, decisions, table, n_tirages, regard_controle, scenario, n_variantes) -> dict:
    from labo import marche as _marche
    from outils import rejouer_ticks
    compte = score.compte_de(str(symbole))                    # indice inconnu : refus, jamais un levier par défaut
    periodes = _periodes(periode)
    per = periodes if len(periodes) > 1 else periodes[0]
    infos = compte | {"periode": [list(x) for x in periodes], "parametres_moteur": _marche.parametres_moteur(),
             "sha256_decisions": hashlib.sha256(decisions.read_bytes()).hexdigest(),
             "sha256_champion": hashlib.sha256(table.read_bytes()).hexdigest()}
    o, frac = rejouer_ticks.lire_decisions(decisions)
    tab = score.lire_table(table)
    motif = "témoin au hasard"
    regard_controle = rejouer_ticks.regard_du_champion(regard_controle, infos["sha256_champion"])
    refus, jours = lier(symbole, periodes, {"champion": (o, frac, tab)}, scenario=scenario, motif=motif, regard_controle=regard_controle)
    infos |= {"n_decisions": int(o["t_dec"].shape[0]), "n_ordres": int(len(tab)), "memes_ordres_que_le_champion": refus["champion"] is None}
    if refus["champion"]:
        return infos | {"raison": refus["champion"]}
    sc = score.calculer(tab, per, levier_max=compte["levier_max"], regard_controle=regard_controle)
    infos |= {"score_strategie": sc.get("score"), "verdict_du_score": sc.get("verdict"), "raisons_du_score": sc.get("raisons", [])}
    if sc.get("verdict") != "OK":
        return infos | {"raison": "score de la stratégie absent, refusé ou non fini"}
    jours = jours[np.isin(jours, score.journees(per))]
    preparations = [_preparer(True, o, jours, frac, n_tirages, graine, mode)
                    for mode, graine in (("jour_et_sens", stats.GRAINE), ("jour_seul", stats.GRAINE + 1))]
    a, b = _tirer_sur(lambda: _blocs_du_marche(symbole, periodes, scenario, motif, regard_controle), fuseau_de({"symbole": symbole}),
                      jours, preparations, _marche.parametres_moteur(), per, regard_controle)
    return infos | juger(sc, a, b, n_variantes)


def main() -> int:
    from outils import empreintes, essais
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--symbole", required=True)
    p.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=(None, None))
    p.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    p.add_argument("--decisions", required=True, help="fichier .npz des décisions prises (t_dec, sens, tp, sl, duree_max, fraction)")
    p.add_argument("--table", required=True, help="liste des ordres exécutés de la stratégie")
    p.add_argument("--etape", type=int, required=True)
    p.add_argument("--tirages", type=int, default=N_TIRAGES_MIN)
    p.add_argument("--variantes", type=int, default=1, help="nombre de variantes essayées s'il dépasse celui du compteur")
    p.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    periode = score.lire_periode(a.periode[0], a.periode[1], a.periodes)
    comptees = max(int(essais.compte(a.etape)["n_essais"]), int(essais.nombre_variantes(a.etape)))
    try:                                                      # une liste illisible est refusée plus bas, avec sa raison
        tab = score.lire_table(a.table)
        sc = {} if a.regard_controle else score.calculer(tab, periode, levier_max=score.levier_du_compte(a.symbole))
        avant = essais.variantes_d_origine(a.etape, score.empreinte_table(tab), sc.get("sharpe_jour"), sc.get("n_jours"))
    except (KeyError, OSError, TypeError, ValueError):
        avant = 0
    res = juger_fichiers(a.symbole, periode, Path(a.decisions), Path(a.table), a.tirages,
                         (a.etape, a.regard_controle) if a.regard_controle else None, n_variantes=max(1, comptees, a.variantes), variantes_d_origine=avant)
    res["etape"] = a.etape
    res["essais_comptes_a_l_etape"] = comptees
    res["empreinte_juges"] = empreintes.empreinte_globale()
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print("BAT LE HASARD" if res["bat_le_hasard"] else "NE BAT PAS LE HASARD",
          json.dumps({"p_valeur": res["p_valeur"], "seuil_corrige": res.get("seuil_corrige"), "raison": res.get("raison")}, ensure_ascii=False))
    return 0 if res["bat_le_hasard"] else 1


if __name__ == "__main__":
    sys.exit(main())
