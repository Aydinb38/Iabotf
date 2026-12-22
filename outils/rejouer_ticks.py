#!/usr/bin/env python3
"""JUGE — rejoue au tick, ordre par ordre, les décisions d'un champion et le note avec l'exécution exacte.

Le moteur rapide (barres d'une seconde, labo/moteur.py) sert à chercher : il est calibré contre le moteur exact au
tick sur des ordres tirés au hasard (outils/calibrer_moteur.py), mais un écart moyen nul sur des ordres au hasard ne
dit rien des ordres qu'une recherche a choisis — elle peut être attirée par les cas où le moteur rapide est trop
favorable. Ce juge mesure donc l'écart sur LES ordres du champion et rend son score avec l'exécution exacte
(labo/moteur_ticks.py : chaque tick, délai d'exécution, stop au prix du tick, objectif seulement s'il est dépassé).

    python outils/rejouer_ticks.py --symbole USTEC --periode 2024-01-01 2025-12-01 --decisions d.npz \\
        --table t.parquet --etape 5 --sortie rapports/etape5/rejeu_ticks.json
    (d.npz : t_dec, sens, tp, sl, duree_max, fraction [, t_limite] — les décisions réellement prises ;
     t.parquet : la liste d'ordres du champion, celle que la machine à boucles a couronnée)

Ce que fait le juge :
  1. il recalcule la fin utilisable de chaque décision (labo.marche.limites) : une décision prise courtier fermé, hors
     de l'horaire habituel de la source, ou trop près de la fin pour sa durée, et une heure limite fournie plus tardive
     que la sienne sont des refus ; l'heure limite utilisée est toujours la sienne ;
  2. il rejoue lui-même les décisions dans le moteur rapide : la liste d'ordres obtenue doit être celle du champion
     (mêmes ordres, mêmes prix, mêmes tailles, mêmes stops, mêmes motifs, mêmes spreads) — sinon les décisions données
     ne sont pas les siennes ;
  3. il rejoue les mêmes décisions tick par tick, mois par mois, avec le demi-spread du laboratoire à chaque tick et
     la latence de référence (labo/config/moteur.json) ; les ticks passent par le gardien des données scellées, et
     leur nombre doit être, seconde par seconde, celui de la couche d'une seconde : des ticks manquants sont un refus ;
  4. positions simultanées : la liste du champion ne doit jamais en avoir plus que `--max-positions` (une par défaut ;
     les morceaux d'un même ordre comptent pour une position) ; au tick, une décision prise alors que ses positions
     exactes sont encore toutes ouvertes n'est pas rejouée, comme le ferait le bot ;
  5. il note les deux listes d'ordres avec le juge du score, sur la même période, et compte à part les ordres qui ont
     traversé un silence imprévu de la source ;
  6. « tient_au_tick » : aucun refus ci-dessus, le score exact n'est pas rejeté, il est positif, et il garde au moins
     PART_GARDEE du score rapide. Le score exact est celui qu'on annonce.
Une entrée mal formée (fichier illisible, colonne absente, valeur non finie) est un refus écrit, pas un plantage.

Code retour : 0 si le champion tient au tick, 1 sinon.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import heapq
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import marche, moteur, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402
from outils import scelle, score  # noqa: E402

PART_GARDEE = 0.50          # le score exact doit garder au moins la moitié du score du moteur rapide
TOLERANCE_PRIX = 1e-9       # pour reconnaître la liste d'ordres du champion
SEUIL_PIC = 0.003           # même filtre des ticks aberrants que la couche d'une seconde et outils/verif_moteur.py
JOURS_DE_SUITE = 4          # jours lus après le mois pour finir ses dernières positions (doublés tant qu'une reste ouverte)
MOTIFS_TICKS = {1: "objectif", 2: "stop", 4: "temps", 5: "fin_seance", 6: "ouvert"}
CHAMPS_COMPARES = ("t_dec", "sens", "t_entree", "t_sortie", "prix_entree", "prix_sortie", "fraction", "sl_initial", "cout_spread_frac")
CHAMPS_FACULTATIFS = ("sl_final", "tp", "frais_frac", "ouvert_fin")      # comparés si la liste du champion les donne
CLES_DE_TRI = ["t_dec", "sens", "t_entree", "t_sortie", "fraction", "sl_initial", "prix_sortie", "prix_entree"]


def _periodes(periode) -> list[tuple]:
    return [tuple(periode)] if isinstance(periode[0], str) else [tuple(x) for x in periode]


def lire_decisions(chemin: Path) -> tuple[dict, np.ndarray]:
    """Décisions du champion, triées par instant de décision. Rend (ordres, fraction)."""
    z = np.load(chemin)
    if not hasattr(z, "files"):
        raise ValueError("décisions : un fichier .npz est attendu")
    manque = [k for k in ("t_dec", "sens", "tp", "sl", "duree_max", "fraction") if k not in z.files]
    if manque:
        raise ValueError(f"décisions incomplètes : colonnes absentes {manque}")
    n = np.atleast_1d(z["t_dec"]).shape[0]

    def col(nom, typ):
        v = np.broadcast_to(np.asarray(z[nom], dtype=np.float64 if typ is np.float64 else None), (n,))
        with np.errstate(invalid="ignore"):
            w = v.astype(typ)
        if typ is np.int64 and not np.array_equal(w, v):
            raise ValueError(f"décisions : colonne « {nom} » absente, non finie ou non entière sur {int((w != v).sum())} lignes")
        return w

    o = {"t_dec": col("t_dec", np.int64), "sens": col("sens", np.int64), "tp": col("tp", np.float64), "sl": col("sl", np.float64),
         "duree_max": col("duree_max", np.int64)}
    if "t_limite" in z.files:
        o["t_limite"] = col("t_limite", np.int64)
    fraction = col("fraction", np.float64)
    ordre = np.argsort(o["t_dec"], kind="stable")
    return {k: np.ascontiguousarray(v[ordre]) for k, v in o.items()}, np.ascontiguousarray(fraction[ordre])


def _defauts_des_decisions(o: dict, fraction: np.ndarray) -> list[str]:
    """Valeurs qu'aucun bot ne peut envoyer (un objectif infini, c'est-à-dire absent, est permis)."""
    with np.errstate(invalid="ignore"):
        faux = {"sens (ni +1 ni -1)": ~np.isin(o["sens"], (-1, 1)), "objectif nul, négatif ou absent": ~(o["tp"] > 0),
                "stop nul, négatif ou non fini": ~((o["sl"] > 0) & np.isfinite(o["sl"])), "durée négative": o["duree_max"] < 0,
                "taille nulle, négative ou non finie": ~((fraction > 0) & np.isfinite(fraction))}
    return [f"décisions mal formées : {nom} sur {int(f.sum())} lignes" for nom, f in faux.items() if f.any()]


def _egales(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Valeurs égales à la tolérance près (deux valeurs absentes ou deux infinis identiques sont égaux)."""
    with np.errstate(invalid="ignore"):
        return (np.abs(u - v) <= TOLERANCE_PRIX * np.maximum(1.0, np.abs(u))) | (u == v) | (np.isnan(u) & np.isnan(v))


def meme_liste(a: pd.DataFrame, b: pd.DataFrame) -> tuple[bool, str]:
    """La liste d'ordres recalculée par le juge est-elle celle du champion ? (mêmes lignes, mêmes prix, mêmes tailles,
    mêmes stops, mêmes motifs de sortie, mêmes spreads payés)"""
    manque = [c for c in (*CHAMPS_COMPARES, "motif") if c not in b.columns]
    if manque:
        return False, f"colonnes absentes de la liste du champion : {manque}"
    if len(a) != len(b):
        return False, f"{len(b)} ordres dans la liste du champion, {len(a)} en rejouant ses décisions"
    x, y = (d.sort_values(CLES_DE_TRI, kind="stable") for d in (a, b))
    for c in (*CHAMPS_COMPARES, *(c for c in CHAMPS_FACULTATIFS if c in b.columns)):
        try:
            egal = _egales(x[c].to_numpy(np.float64), y[c].to_numpy(np.float64))
        except (TypeError, ValueError):
            return False, f"colonne « {c} » de la liste du champion : des valeurs ne sont pas des nombres"
        if not egal.all():
            return False, f"colonne « {c} » différente sur {int((~egal).sum())} ordres"
    autre = x["motif"].astype(str).to_numpy() != y["motif"].astype(str).to_numpy()
    if autre.any():
        return False, f"colonne « motif » différente sur {int(autre.sum())} ordres"
    return True, f"{len(a)} ordres identiques"


def _groupes_du_champion(a: pd.DataFrame, b: pd.DataFrame, n: int) -> np.ndarray:
    """Groupe déclaré par la liste du champion `b` pour chacune des `n` décisions (`a` : la même liste, recalculée, où
    `groupe` est le rang de la décision). Une décision sans groupe déclaré forme un groupe à elle seule."""
    groupe = np.arange(n, dtype=np.int64)
    if "groupe" in b.columns:
        x, y = (d.sort_values(CLES_DE_TRI, kind="stable") for d in (a, b))
        codes, _ = pd.factorize(y["groupe"].to_numpy())
        rang = x["groupe"].to_numpy(np.int64)
        connu = codes >= 0
        premier = np.full(int(codes.max(initial=-1)) + 1, n, dtype=np.int64)       # un groupe porte le rang de sa première décision
        np.minimum.at(premier, codes[connu], rang[connu])
        groupe[rang[connu]] = premier[codes[connu]]
    return groupe


def _lire_mois(sym: str, y: int, m: int, motif: str, regard) -> tuple[np.ndarray, np.ndarray]:
    t, bid, ask, _ = acces.lire_ticks(sym, y, m, motif, regard_controle=regard)
    g, *_ = _filtrer(t, bid, ask, SEUIL_PIC)
    return t[g], 0.5 * (bid[g] + ask[g])


def _blocs(debut: str, fin: str) -> list[dict]:
    """Découpe [debut, fin) en blocs d'un mois civil. Les décisions de [d, f) (secondes) d'un bloc sont jouées sur le
    marché qui commence à iso_a et finit quelques jours après le mois (`_fin_de_bloc`)."""
    d_s, f_s = acces._s(debut), acces._s(fin)
    blocs = []
    for (y, mo) in acces._mois_entre(d_s, f_s):
        suivant = _dt.date(y + (mo == 12), mo % 12 + 1, 1)
        d_mois, f_mois = acces._minuit(f"{y:04d}-{mo:02d}-01"), acces._minuit(suivant.isoformat())
        iso_a = max(_dt.date(y, mo, 1), _dt.date.fromisoformat(debut))
        blocs.append({"y": y, "mo": mo, "d": max(d_mois, d_s), "f": min(f_mois, f_s), "suivant": suivant, "iso_a": iso_a.isoformat()})
    return blocs


def _fin_de_bloc(bloc: dict, fin: str, suite: int) -> str:
    """Fin (date ISO) du marché d'un bloc : `suite` jours après son mois, jamais au-delà de la période jugée."""
    return min(bloc["suivant"] + _dt.timedelta(days=suite), _dt.date.fromisoformat(fin)).isoformat()


def _inacheve(r: dict, fin_s: int) -> bool:
    """Un ordre est-il encore ouvert (ou en cours de sortie) à la fin des données du bloc ?"""
    return bool(((r["etat"] == moteur.OUVERT) | ((r["etat"] > 0) & (r["t_sortie"] >= fin_s))).any())


def _lire_plage(sym: str, a: int, b: int, motif: str, regard, garde: dict) -> tuple[np.ndarray, np.ndarray]:
    """Ticks de [a, b) (secondes). `garde` évite de relire un mois : seuls les mois de la plage y restent."""
    mois = list(acces._mois_entre(a, b))
    for k in [k for k in garde if k not in mois]:
        del garde[k]
    for k in mois:
        if k not in garde:
            try:
                garde[k] = _lire_mois(sym, *k, motif, regard)
            except FileNotFoundError:
                continue                  # les ticks absents se voient au compte seconde par seconde (`_rejouer_bloc`)
    lus = [garde[k] for k in mois if k in garde]
    if not lus:
        return np.zeros(0, np.int64), np.zeros(0)
    t, mid = (np.concatenate([x[i] for x in lus]) if len(lus) > 1 else lus[0][i] for i in (0, 1))
    i, j = np.searchsorted(t, [a * 1000, b * 1000], side="left")
    return t[i:j], mid[i:j]


def _ticks_en_ecart(m: dict, a: int, b: int, rang: np.ndarray, exact: np.ndarray) -> int:
    """Ticks manquants ou en trop : somme, seconde par seconde, des écarts entre les ticks relus et la colonne `n` du
    marché sur [a, b). Les deux viennent de la même archive par le même filtre : l'égalité est exacte."""
    i, j = np.searchsorted(m["sec"], [a, b], side="left")
    relus = np.bincount(rang[exact], minlength=m["sec"].shape[0])[i:j]
    attendus = np.asarray(m["n"][i:j], dtype=np.int64)
    relus = np.where(attendus == 65535, np.minimum(relus, 65535), relus)      # plafond de la colonne (labo/donnees/convertir.py)
    return int(np.abs(relus - attendus).sum() + (~exact).sum())


def _rejouer_bloc(sym: str, m: dict, o: dict, a: int, b: int, latence_ms: int, dist_min: float, motif: str, regard,
                  garde: dict):
    """Rejoue tick par tick les ordres `o` sur les ticks de [a, b) (secondes) ; le marché `m` doit couvrir cette plage.
    Rend (résultat au format du moteur rapide, nombre de ticks lus, ticks en écart avec `m`), ou (None, 0, écart) sans ticks."""
    t, mid = _lire_plage(sym, a, b, motif, regard, garde)
    # demi-spread du compte visé à chaque tick : celui de sa seconde dans le marché du laboratoire
    sec_t = t // 1000
    idx = np.minimum(np.searchsorted(m["sec"], sec_t), max(m["sec"].shape[0] - 1, 0))
    exact = m["sec"][idx] == sec_t if m["sec"].shape[0] else np.zeros(t.shape[0], bool)
    ecart = _ticks_en_ecart(m, a, b, idx, exact)
    if t.shape[0] == 0 or m["sec"].shape[0] == 0:
        return None, 0, ecart
    idx[~exact] = np.maximum(idx[~exact] - 1, 0)
    demi_t = np.ascontiguousarray(m["demi"][idx], dtype=np.float64)
    r = moteur_ticks.simuler_ticks(t, mid, demi_t, o, latence_ms=latence_ms, dist_min=dist_min)
    ie = np.maximum(np.searchsorted(t, r["t_entree_ms"], side="right") - 1, 0)      # tick d'exécution de l'entrée
    return {"etat": r["etat"], "t_entree": r["t_entree_ms"] // 1000, "t_sortie": r["t_sortie_ms"] // 1000,
            "prix_entree": r["prix_entree"], "prix_sortie": r["prix_sortie"], "prix_ref": r["prix_ref"],
            "demi_entree": np.where(r["etat"] > 0, demi_t[ie], 0.0)}, int(t.shape[0]), ecart


def _resultat_vide(n: int) -> dict:
    return {"etat": np.zeros(n, np.int8), "t_entree": np.zeros(n, np.int64), "prix_entree": np.zeros(n),
            "t_sortie": np.zeros(n, np.int64), "prix_sortie": np.zeros(n), "prix_ref": np.zeros(n), "demi_entree": np.zeros(n)}


def _infos_vides() -> dict:
    return {"mois_rejoues": [], "ticks_lus": 0, "mois_sans_ticks": [], "mois_ticks_manquants": {}}


def _noter_bloc(infos: dict, nom: str, r: dict | None, lus: int, ecart: int) -> None:
    infos["mois_sans_ticks" if r is None else "mois_rejoues"].append(nom)
    infos["ticks_lus"] += lus
    if ecart:
        infos["mois_ticks_manquants"][nom] = ecart


def rejouer_au_tick(sym: str, m: dict, o: dict, debut_s: int, fin_s: int, latence_ms: int, dist_min: float,
                    motif: str, regard=None) -> tuple[dict, dict]:
    """Rejoue les ordres `o` tick par tick sur un marché `m` qui couvre toute la période. Rend (résultat au format du
    moteur rapide, renseignements).

    Les ticks sont lus mois par mois (seuls les mois qui ont des décisions) et coupés à [debut_s, fin_s) : comme dans
    le moteur rapide, une position encore ouverte à la fin de la période est une position laissée ouverte."""
    res, infos, garde = _resultat_vide(o["t_dec"].shape[0]), _infos_vides(), {}
    for (y, mo) in acces._mois_entre(debut_s, fin_s):
        d_mois = acces._minuit(f"{y:04d}-{mo:02d}-01")
        f_mois = acces._minuit(f"{y + (mo == 12):04d}-{mo % 12 + 1:02d}-01")
        sel = np.where((o["t_dec"] >= max(d_mois, debut_s)) & (o["t_dec"] < min(f_mois, fin_s)))[0]
        if sel.shape[0] == 0:
            continue
        o_b, suite = {k: v[sel] for k, v in o.items()}, JOURS_DE_SUITE
        while True:
            b = min(f_mois + suite * acces.JOUR, fin_s)
            r, lus, ecart = _rejouer_bloc(sym, m, o_b, max(d_mois, debut_s), b, latence_ms, dist_min, motif, regard, garde)
            if r is None or b >= fin_s or not _inacheve(r, b):
                break
            suite = max(1, 2 * suite)
        for k in res if r is not None else ():
            res[k][sel] = r[k]
        _noter_bloc(infos, f"{y:04d}-{mo:02d}", r, lus, ecart)
    return res, infos


def _silences(m: dict, r: dict) -> np.ndarray:
    """Ordres exécutés qui ont traversé un silence imprévu de la source (l'entrée est ramenée à la seconde cotée qui
    la précède : au tick, une exécution tombe quelques millisecondes après la dernière cotation)."""
    i = np.maximum(np.searchsorted(m["sec"], r["t_entree"], side="right") - 1, 0)
    return (r["etat"] > 0) & marche.traverse_silence(m["sec"], m["sec"][i], r["t_sortie"])


def rejouer_par_mois(symbole: str, debut: str, fin: str, o: dict, *, scenario: str = "base", latence_ms: int | None = None,
                     motif: str = "rejeu au tick", regard_controle: tuple | None = None) -> tuple[dict, dict, dict, dict]:
    """Rejoue les décisions `o` de [debut, fin) dans les deux moteurs, mois par mois (mémoire bornée).

    Rend (ordres avec l'heure limite recalculée par le juge, résultat du moteur rapide, résultat du moteur exact au tick,
    renseignements). Le marché d'un instant ne dépend pas de la période lue (ancrage mensuel de labo/marche.py) : le
    résultat est exactement celui d'une lecture du marché en une seule fois (pièges D27 et D33). Quand un ordre d'un
    bloc est encore ouvert à la fin de son marché et que la période continue, le bloc est rejoué avec une suite deux
    fois plus longue, jusqu'à ce que tout soit soldé ou que la période finisse.

    Renseignements, en plus des ticks lus : `non_admises` et `limite_trop_tardive` (masques des décisions refusées par
    `marche.limites`), `silence_rapide` et `silence_tick` (masques des ordres qui ont traversé un silence imprévu)."""
    pm = marche.parametres_moteur()
    latence = int(marche.config()["latence_reference_ms"]) if latence_ms is None else int(latence_ms)
    o = dict(o)
    n = o["t_dec"].shape[0]
    fin_s = acces._s(fin)
    donnee = o.get("t_limite")
    o["t_limite"] = np.full(n, -1, np.int64)
    r1, r0, infos, garde = _resultat_vide(n), _resultat_vide(n), _infos_vides(), {}
    infos |= {k: np.zeros(n, bool) for k in ("non_admises", "limite_trop_tardive", "silence_rapide", "silence_tick")}
    for bloc in _blocs(debut, fin):
        sel = np.where((o["t_dec"] >= bloc["d"]) & (o["t_dec"] < bloc["f"]))[0]
        if sel.shape[0] == 0:
            continue
        suite = JOURS_DE_SUITE
        while True:
            iso_b = _fin_de_bloc(bloc, fin, suite)
            b = min(acces._s(iso_b), fin_s)
            m = None                                                  # libère l'ancien marché avant de lire le nouveau
            m = marche.charger(symbole, bloc["iso_a"], iso_b, scenario=scenario, motif=motif, regard_controle=regard_controle)
            lim = marche.limites(m, o["t_dec"][sel], symbole)
            o["t_limite"][sel] = lim["t_limite"]
            o_b = {k: v[sel] for k, v in o.items()}
            r = moteur.simuler(m, o_b, **pm)
            rt, lus, ecart = _rejouer_bloc(symbole, m, o_b, bloc["d"], b, latence, pm["dist_min"], motif, regard_controle, garde)
            if b >= fin_s or not (_inacheve(r, b) or (rt is not None and _inacheve(rt, b))):
                break
            suite = max(1, 2 * suite)
        infos["non_admises"][sel] = ~lim["admis"](o_b["duree_max"])
        if donnee is not None:
            infos["limite_trop_tardive"][sel] = np.asarray(donnee)[sel] > lim["t_limite"]
        for k in r1:
            r1[k][sel] = r[k]
        infos["silence_rapide"][sel] = _silences(m, r)
        if rt is not None:
            for k in r0:
                r0[k][sel] = rt[k]
            infos["silence_tick"][sel] = _silences(m, rt)
        _noter_bloc(infos, f"{bloc['y']:04d}-{bloc['mo']:02d}", rt, lus, ecart)
    return o, r1, r0, infos


def _unites(t_dec: np.ndarray, sens: np.ndarray | None, groupe: np.ndarray | None) -> np.ndarray:
    """Position de chaque ordre : les morceaux d'un même ordre (même groupe, même instant de décision, même sens) forment
    une seule position ; deux décisions différentes en font deux, même si elles déclarent le même groupe."""
    if groupe is None:
        return np.arange(t_dec.shape[0], dtype=np.int64)
    sens = np.zeros(t_dec.shape[0], np.int64) if sens is None else sens
    return np.unique(np.column_stack([t_dec, sens, groupe]), axis=0, return_inverse=True)[1].reshape(-1)


def une_position_a_la_fois(t_dec: np.ndarray, t_sortie: np.ndarray, execute: np.ndarray, max_positions: int = 1,
                           groupe: np.ndarray | None = None, sens: np.ndarray | None = None) -> np.ndarray:
    """Décisions rejouées : à l'instant de la décision, moins de `max_positions` positions exactes sont encore ouvertes
    (même règle que labo/moteur.py : une position fermée dans la seconde de la décision est encore ouverte)."""
    pris = np.zeros(t_dec.shape[0], bool)
    if not execute.any():
        return pris
    u = _unites(t_dec, sens, groupe)
    fin = np.full(int(u.max()) + 1, np.iinfo(np.int64).min)
    np.maximum.at(fin, u[execute], t_sortie[execute])                 # la position dure jusqu'à son dernier morceau
    decide: dict[int, bool] = {}
    sorties: list = []
    for i in np.argsort(t_dec, kind="stable"):
        if not execute[i]:
            continue
        k = int(u[i])
        if k not in decide:
            while sorties and sorties[0] < t_dec[i]:
                heapq.heappop(sorties)
            decide[k] = len(sorties) < max_positions
            if decide[k]:
                heapq.heappush(sorties, int(fin[k]))
        pris[i] = decide[k]
    return pris


def positions_simultanees(t_dec: np.ndarray, t_sortie: np.ndarray, execute: np.ndarray, groupe: np.ndarray | None = None,
                          sens: np.ndarray | None = None) -> int:
    """Plus grand nombre de positions ouvertes en même temps (mêmes conventions que `une_position_a_la_fois`)."""
    if not execute.any():
        return 0
    u = _unites(t_dec, sens, groupe)[execute]
    t, s = t_dec[execute], t_sortie[execute]
    debut, fin = np.full(int(u.max()) + 1, np.iinfo(np.int64).max), np.full(int(u.max()) + 1, np.iinfo(np.int64).min)
    np.minimum.at(debut, u, t)
    np.maximum.at(fin, u, s)
    vus = np.unique(u)
    debut, fin = np.sort(debut[vus]), np.sort(fin[vus])
    ouvertes = np.arange(1, debut.shape[0] + 1) - np.searchsorted(fin, debut, side="left")      # fermées avant la seconde de décision
    return int(ouvertes.max())


def table_au_tick(res: dict, o: dict, fraction: np.ndarray, pris: np.ndarray, groupe: np.ndarray | None = None) -> pd.DataFrame:
    """Liste d'ordres au format du juge du score, à partir du rejeu au tick."""
    idx = np.where(pris & (res["etat"] > 0))[0]
    sens = o["sens"][idx]
    ref, pe = res["prix_ref"][idx], res["prix_entree"][idx]
    stop = ref - sens * o["sl"][idx]
    return pd.DataFrame({
        "groupe": idx if groupe is None else groupe[idx], "t_dec": o["t_dec"][idx], "t_entree": res["t_entree"][idx], "t_sortie": res["t_sortie"][idx],
        "sens": sens, "prix_entree": pe, "prix_sortie": res["prix_sortie"][idx], "fraction": fraction[idx], "frais_frac": 0.0,
        "sl_initial": stop, "sl_final": stop, "tp": ref + sens * o["tp"][idx], "ouvert_fin": res["etat"][idx] == 6,
        "motif": [MOTIFS_TICKS[int(e)] for e in res["etat"][idx]], "cout_spread_frac": 2.0 * res["demi_entree"][idx] / pe,
    })


def _resume(sc: dict) -> dict:
    cles = ("verdict", "score", "croissance_jour_pb", "gain_jour_moyen_pb", "n_jours", "n_trades", "trades_par_jour",
            "gagnants_par_jour", "win_rate", "gain_moyen_pb", "perte_moyenne_pb", "frais_spread_par_trade_pb",
            "part_journees_gagnantes", "perte_max", "raisons")
    return {k: sc.get(k) for k in cles if k in sc}


def _silences_en_clair(r: dict, sens: np.ndarray, masque: np.ndarray) -> dict:
    """Nombre d'ordres du masque et leur résultat moyen, en spreads de l'ordre."""
    k = masque & (r["demi_entree"] > 0)
    g = sens[k] * (r["prix_sortie"][k] - r["prix_entree"][k]) / (2.0 * r["demi_entree"][k])
    return {"ordres": int(masque.sum()), "resultat_moyen_en_spreads": float(g.mean()) if g.shape[0] else None}


def _entete(symbole: str, periodes: list, scenario: str, latence: int, max_positions) -> dict:
    """Ce que la porte compare au champion ; complété par les empreintes dans `juger_fichiers`."""
    c = marche.config()
    return {"juge": "outils/rejouer_ticks.py", "symbole": symbole, "periode": [list(x) for x in periodes], "scenario": scenario,
            "latence_ms": latence, "reglages_de_reference": bool(scenario == "base" and latence == int(c["latence_reference_ms"])),
            "dist_min": marche.parametres_moteur()["dist_min"], "max_positions": max_positions}


def _refus(entete: dict, raisons: list[str]) -> tuple[dict, pd.DataFrame]:
    """Rapport d'un rejeu impossible : l'entrée est mal formée ou les données manquent."""
    return entete | {"memes_ordres_que_le_champion": False, "score_rapide": None, "score_au_tick": None, "part_gardee": None,
                     "tient_au_tick": False, "raisons": raisons}, pd.DataFrame()


def juger(symbole: str, periode, o: dict, fraction: np.ndarray, table_champion: pd.DataFrame, *, max_positions: int = 1,
          regard_controle: tuple | None = None, scenario: str = "base", latence_ms: int | None = None) -> tuple[dict, pd.DataFrame]:
    """Rejoue les décisions dans les deux moteurs et juge. Rend (rapport, liste d'ordres au tick)."""
    periodes = _periodes(periode)
    debut, fin = min(a for a, _ in periodes), max(b for _, b in periodes)
    per = periodes if len(periodes) > 1 else periodes[0]
    latence = int(marche.config()["latence_reference_ms"]) if latence_ms is None else int(latence_ms)
    entete = _entete(symbole, periodes, scenario, latence, max_positions)
    fraction = np.asarray(fraction, dtype=np.float64)
    mal_formees = _defauts_des_decisions(o, fraction)
    if int(max_positions) != max_positions or max_positions < 1:
        mal_formees.append(f"réglage max_positions invalide : {max_positions}")
    if mal_formees:
        return _refus(entete, mal_formees)
    d_s, f_s = acces._s(debut), acces._s(fin)
    try:
        o, r1, r0, infos = rejouer_par_mois(symbole, debut, fin, o, scenario=scenario, latence_ms=latence,
                                            motif="rejeu au tick du champion", regard_controle=regard_controle)
    except FileNotFoundError as x:
        return _refus(entete, [f"données de marché absentes : {x}"])
    n = o["t_dec"].shape[0]
    dehors = int(((o["t_dec"] < d_s) | (o["t_dec"] >= f_s)).sum())
    table_rapide = moteur.vers_table(r1, o, fraction)
    meme, detail = meme_liste(table_rapide, table_champion)
    groupe = _groupes_du_champion(table_rapide, table_champion, n) if meme else np.arange(n, dtype=np.int64)
    table_rapide["groupe"] = groupe[table_rapide["groupe"].to_numpy(np.int64)]
    if dehors:
        meme, detail = False, f"{dehors} décisions en dehors de la période jugée"
    s = o["sens"]
    observees = positions_simultanees(o["t_dec"], r1["t_sortie"], r1["etat"] > 0, groupe, s)
    # jamais plus de places au tick que le champion n'en a vraiment utilisé : un réglage trop large n'aide pas
    places = min(int(max_positions), max(1, observees))
    pris = une_position_a_la_fois(o["t_dec"], r0["t_sortie"], r0["etat"] > 0, places, groupe, s)
    table_ticks = table_au_tick(r0, o, fraction, pris, groupe)
    sc_r = score.calculer(table_rapide, per)
    sc_t = score.calculer(table_ticks, per)
    # écart ordre par ordre (ordres exécutés par les deux moteurs), en spreads de l'ordre
    deux = (r1["etat"] > 0) & (r0["etat"] > 0)
    spread = 2.0 * np.where(r1["demi_entree"] > 0, r1["demi_entree"], np.nan)
    ecart = (s * (r1["prix_sortie"] - r1["prix_entree"]) - s * (r0["prix_sortie"] - r0["prix_entree"])) / spread
    e1 = np.where(r1["etat"] == 3, 2, np.where(r1["etat"] == 5, 4, r1["etat"]))
    e0 = np.where(r0["etat"] == 5, 4, r0["etat"])
    nd = int(deux.sum())
    non_admises, tardives = int(infos["non_admises"].sum()), int((infos["limite_trop_tardive"] & ~infos["non_admises"]).sum())
    raisons = []
    if non_admises:
        premiere = _dt.datetime.fromtimestamp(int(o["t_dec"][np.argmax(infos["non_admises"])]), _dt.timezone.utc)
        raisons.append(f"{non_admises} décisions non admises (courtier fermé, source muette d'habitude à cette heure, ou durée qui ne "
                       f"tient pas avant la fin) ; la première : {premiere:%Y-%m-%d %H:%M:%S} UTC")
    if tardives:
        raisons.append(f"{tardives} heures limites (t_limite) plus tardives que celle du laboratoire")
    if not meme:
        raisons.append("les décisions données ne redonnent pas la liste d'ordres du champion : " + detail)
    if observees > max_positions:
        raisons.append(f"le champion a eu jusqu'à {observees} positions ouvertes en même temps, le réglage max_positions en permet {max_positions}")
    if infos["mois_sans_ticks"]:
        raisons.append(f"mois sans ticks : {infos['mois_sans_ticks']}")
    if infos["mois_ticks_manquants"]:
        raisons.append(f"ticks manquants ou en trop par rapport à la couche d'une seconde (mois : nombre) : {infos['mois_ticks_manquants']}")
    if sc_t.get("verdict") != "OK":
        raisons.append(f"score au tick : {sc_t.get('verdict')} {sc_t.get('raisons') or ''}".strip())
    elif not (sc_t["score"] > 0):
        raisons.append(f"score au tick négatif ou nul : {sc_t['score']:.3f} pb/j")
    elif sc_r.get("verdict") != "OK" or not (sc_t["score"] >= PART_GARDEE * sc_r["score"]):
        raisons.append(f"le score au tick ({sc_t['score']:.3f} pb/j) garde moins de {PART_GARDEE:.0%} du score rapide "
                       f"({sc_r.get('score')} pb/j)")
    part = (sc_t["score"] / sc_r["score"]) if (sc_t.get("score") is not None and sc_r.get("score") and sc_r["score"] > 0) else None
    rapport = entete | {
        "max_positions": int(max_positions), "positions_simultanees_observees": observees, "positions_permises_au_tick": places,
        "n_decisions": n, "decisions_non_admises": non_admises, "limites_trop_tardives": tardives,
        "ordres_du_champion": int(len(table_champion)), "ordres_rapides": int((r1["etat"] > 0).sum()),
        "ordres_au_tick": int((r0["etat"] > 0).sum()), "ordres_au_tick_gardes": int(len(table_ticks)),
        "decisions_non_rejouees_position_encore_ouverte": int(((r0["etat"] > 0) & ~pris).sum()),
        "memes_ordres_que_le_champion": bool(meme), "detail_champion": detail,
        "score_rapide": sc_r.get("score"), "score_au_tick": sc_t.get("score"), "part_gardee": part,
        "rapide": _resume(sc_r), "au_tick": _resume(sc_t),
        "ordre_par_ordre": {
            "executes_par_les_deux": nd,
            "meme_issue_part": float((e1[deux] == e0[deux]).mean()) if nd else None,
            "ecart_moyen_en_spreads": float(np.nanmean(ecart[deux])) if nd else None,
            "erreur_type_en_spreads": float(np.nanstd(ecart[deux]) / np.sqrt(nd)) if nd else None,
            "ecart_quantiles_1_25_50_75_99_en_spreads": [float(x) for x in np.nanquantile(ecart[deux], [0.01, 0.25, 0.5, 0.75, 0.99])] if nd else None,
            "sens_de_l_ecart": "positif = le moteur rapide est plus favorable que l'exécution exacte",
        },
        "silences_imprevus_traverses": {"moteur_rapide": _silences_en_clair(r1, s, infos["silence_rapide"]),
                                        "au_tick": _silences_en_clair(r0, s, infos["silence_tick"] & pris)},
        "mois_rejoues": infos["mois_rejoues"], "ticks_lus": infos["ticks_lus"], "mois_sans_ticks": infos["mois_sans_ticks"],
        "mois_ticks_manquants": infos["mois_ticks_manquants"],
        "seuils": {"part_gardee": PART_GARDEE}, "tient_au_tick": not raisons, "raisons": raisons,
    }
    return rapport, table_ticks


def _sha256(chemin: Path) -> str | None:
    return hashlib.sha256(chemin.read_bytes()).hexdigest() if chemin.is_file() else None


def juger_fichiers(symbole: str, periode, decisions: Path, table: Path, **options) -> tuple[dict, pd.DataFrame]:
    decisions, table = Path(decisions), Path(table)
    try:
        (o, fraction), champion = lire_decisions(decisions), score.lire_table(table)
    except Exception as x:  # noqa: BLE001 — quel que soit le défaut du fichier donné, la réponse est un refus écrit
        latence = options.get("latence_ms") or int(marche.config()["latence_reference_ms"])
        rapport, table_ticks = _refus(_entete(symbole, _periodes(periode), options.get("scenario", "base"), latence,
                                              options.get("max_positions", 1)), [f"fichier illisible ou incomplet : {x}"])
    else:
        rapport, table_ticks = juger(symbole, periode, o, fraction, champion, **options)
    rapport["sha256_decisions"], rapport["sha256_champion"] = _sha256(decisions), _sha256(table)
    return rapport, table_ticks


def main() -> int:
    from outils import empreintes
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--symbole", required=True)
    p.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=(None, None))
    p.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    p.add_argument("--decisions", required=True, help="fichier .npz des décisions prises (t_dec, sens, tp, sl, duree_max, fraction)")
    p.add_argument("--table", required=True, help="liste des ordres exécutés du champion")
    p.add_argument("--etape", type=int, required=True)
    p.add_argument("--max-positions", type=int, default=1, help="positions simultanées du champion (défaut : une)")
    p.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    p.add_argument("--sortie", required=True)
    p.add_argument("--sortie-table", default=None, help="où garder la liste d'ordres rejouée au tick (.parquet)")
    a = p.parse_args()
    periode = score.lire_periode(a.periode[0], a.periode[1], a.periodes)
    rapport, table_ticks = juger_fichiers(a.symbole, periode, Path(a.decisions), Path(a.table), max_positions=a.max_positions,
                                          regard_controle=(a.etape, a.regard_controle) if a.regard_controle else None)
    rapport["etape"] = a.etape
    rapport["empreinte_juges"] = empreintes.empreinte_globale()
    if a.sortie_table:
        Path(a.sortie_table).parent.mkdir(parents=True, exist_ok=True)
        table_ticks.to_parquet(a.sortie_table, index=False)
        rapport["table_au_tick"] = a.sortie_table
        rapport["sha256_table_au_tick"] = hashlib.sha256(Path(a.sortie_table).read_bytes()).hexdigest()
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(rapport, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print("TIENT AU TICK" if rapport["tient_au_tick"] else "NE TIENT PAS AU TICK",
          json.dumps({"score_rapide": rapport["score_rapide"], "score_au_tick": rapport["score_au_tick"],
                      "raisons": rapport["raisons"]}, ensure_ascii=False))
    return 0 if rapport["tient_au_tick"] else 1


if __name__ == "__main__":
    sys.exit(main())
