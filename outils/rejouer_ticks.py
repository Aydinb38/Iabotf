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
     que la sienne sont des refus ; l'heure limite utilisée est toujours la sienne (une limite plus tôt qui change la
     liste d'ordres est donc un refus : pour sortir plus tôt, le champion raccourcit `duree_max`) ;
  2. il rejoue lui-même les décisions dans le moteur rapide : la liste d'ordres obtenue doit être celle du champion
     (mêmes ordres, mêmes prix, mêmes tailles, mêmes stops, mêmes motifs, mêmes spreads, mêmes marques « silence ») —
     sinon les décisions données ne sont pas les siennes. Une marque « silence » fausse, dans un sens ou dans l'autre, est
     un refus : elle excuserait une position gardée d'une séance à l'autre (outils/interdits.py) ;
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
import contextlib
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

from labo import couts, marche, moteur, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402
from outils import interdits, scelle, score  # noqa: E402

PART_GARDEE = 0.50          # le score exact doit garder au moins la moitié du score du moteur rapide
TOLERANCE_PRIX = 1e-9       # pour reconnaître la liste d'ordres du champion
SEUIL_PIC = 0.003           # même filtre des ticks aberrants que la couche d'une seconde et outils/verif_moteur.py
JOURS_DE_SUITE = 4          # jours lus après le mois pour finir ses dernières positions (doublés tant qu'une reste ouverte)
MOTIFS_TICKS = {1: "objectif", 2: "stop", 4: "temps", 5: "fin_seance", 6: "ouvert"}
CHAMPS_COMPARES = ("t_dec", "sens", "t_entree", "t_sortie", "prix_entree", "prix_sortie", "fraction", "sl_initial", "cout_spread_frac")
CHAMPS_FACULTATIFS = ("sl_final", "tp", "frais_frac", "ouvert_fin")      # comparés si la liste du champion les donne
CLES_DE_TRI = ("t_dec", "sens", "t_entree", "t_sortie", "fraction", "sl_initial", "prix_sortie", "prix_entree")
CLES_FACULTATIVES = ("tp", "sl_final", "frais_frac", "cout_spread_frac")      # départagent les morceaux d'un même ordre sortis ensemble
COLONNES_DECISIONS = {"t_dec": np.int64, "sens": np.int64, "tp": np.float64, "sl": np.float64, "duree_max": np.int64}
DUREE_MAX = 366 * 86400     # au-delà, une durée est une erreur (et ferait déborder les calculs en millisecondes)


def _periodes(periode) -> list[tuple]:
    return [tuple(periode)] if isinstance(periode[0], str) else [tuple(x) for x in periode]


def _periodes_lues(periode) -> tuple[list[tuple], list[str]]:
    """(périodes, défauts) : chaque période est un couple de dates ISO « AAAA-MM-JJ », la fin après le début."""
    try:
        periodes = _periodes(periode)
        justes = bool(periodes) and all(len(x) == 2 and all(_dt.date.fromisoformat(d).isoformat() == d for d in x) and x[0] < x[1]
                                        for x in periodes)
    except (TypeError, ValueError, KeyError, IndexError):
        justes = False
    if justes:
        return periodes, []
    return [], [f"période invalide : {str(periode)[:100]} (attendu : deux dates AAAA-MM-JJ, la fin après le début)"]


def _colonne(nom: str, valeurs, typ, n: int) -> np.ndarray:
    """Une colonne de `n` nombres (une valeur seule vaut pour toutes les lignes) ; ValueError sinon."""
    try:
        v = np.broadcast_to(np.asarray(valeurs, dtype=np.float64 if typ is np.float64 else None), (n,))
        with np.errstate(invalid="ignore"):
            w = v.astype(typ)
    except (TypeError, ValueError, OverflowError) as x:
        raise ValueError(f"décisions : colonne « {nom} » illisible ou d'une autre longueur que « t_dec » ({n} lignes) : {x}") from None
    if typ is np.int64 and not np.array_equal(w, v):
        raise ValueError(f"décisions : colonne « {nom} » absente, non finie ou non entière sur {int((w != v).sum())} lignes")
    return w


def _mettre_en_forme(o, fraction) -> tuple[dict, np.ndarray]:
    """Décisions en colonnes de même longueur et du bon type, dans l'ordre donné ; ValueError si c'est impossible."""
    absentes = [k for k in COLONNES_DECISIONS if o.get(k) is None]
    if absentes:
        raise ValueError(f"décisions incomplètes : colonnes absentes {absentes}")
    n = np.atleast_1d(o["t_dec"]).shape[0]
    types = COLONNES_DECISIONS | ({"t_limite": np.int64} if o.get("t_limite") is not None else {})
    return {k: _colonne(k, o[k], typ, n) for k, typ in types.items()}, _colonne("fraction", fraction, np.float64, n)


def lire_decisions(chemin: Path) -> tuple[dict, np.ndarray]:
    """Décisions du champion, triées par instant de décision. Rend (ordres, fraction)."""
    z = np.load(chemin)
    if not hasattr(z, "files"):
        raise ValueError("décisions : un fichier .npz est attendu")
    manque = [k for k in (*COLONNES_DECISIONS, "fraction") if k not in z.files]
    if manque:
        raise ValueError(f"décisions incomplètes : colonnes absentes {manque}")
    o, fraction = _mettre_en_forme({k: z[k] for k in (*COLONNES_DECISIONS, "t_limite") if k in z.files}, z["fraction"])
    ordre = np.argsort(o["t_dec"], kind="stable")
    return {k: np.ascontiguousarray(v[ordre]) for k, v in o.items()}, np.ascontiguousarray(fraction[ordre])


def _defauts_des_decisions(o: dict, fraction: np.ndarray) -> list[str]:
    """Valeurs qu'aucun bot ne peut envoyer (un objectif infini, c'est-à-dire absent, est permis)."""
    with np.errstate(invalid="ignore"):
        faux = {"sens (ni +1 ni -1)": ~np.isin(o["sens"], (-1, 1)), "objectif nul, négatif ou absent": ~(o["tp"] > 0),
                "stop nul, négatif ou non fini": ~((o["sl"] > 0) & np.isfinite(o["sl"])), "durée négative ou de plus d'un an": (o["duree_max"] < 0) | (o["duree_max"] > DUREE_MAX),
                "taille nulle, négative ou non finie": ~((fraction > 0) & np.isfinite(fraction))}
    return [f"décisions mal formées : {nom} sur {int(f.sum())} lignes" for nom, f in faux.items() if f.any()]


def _egales(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Valeurs égales à la tolérance près (deux valeurs absentes ou deux infinis identiques sont égaux)."""
    with np.errstate(invalid="ignore"):
        return (np.abs(u - v) <= TOLERANCE_PRIX * np.maximum(1.0, np.abs(u))) | (u == v) | (np.isnan(u) & np.isnan(v))


def _rangement(x: dict, y: dict) -> tuple[np.ndarray, np.ndarray]:
    """Ordre des lignes qui met deux listes d'ordres face à face. Les clés sont arrondies (1e-9) : une liste relue d'un
    fichier texte peut différer au dernier chiffre. Un ordre en deux paliers donne deux lignes qui ne se distinguent
    que par leur objectif quand elles sortent ensemble : les colonnes facultatives présentes des deux côtés départagent."""
    cles = [*CLES_DE_TRI, *(c for c in CLES_FACULTATIVES if c in x and c in y)]
    return tuple(np.lexsort([np.round(d[c], 9) for c in reversed(cles)]) for d in (x, y))


def _colonnes_nombres(d: pd.DataFrame, noms) -> dict:
    """Colonnes d'une liste d'ordres en nombres ; ValueError qui nomme la première illisible."""
    res = {}
    for c in noms:
        try:
            res[c] = d[c].to_numpy(np.float64)
            if res[c].ndim != 1:
                raise ValueError("colonne en double")
        except (TypeError, ValueError):
            raise ValueError(f"colonne « {c} » de la liste du champion : des valeurs ne sont pas des nombres") from None
    return res


def _face_a_face(a: pd.DataFrame, b: pd.DataFrame) -> tuple[dict, dict, np.ndarray, np.ndarray]:
    noms = (*CHAMPS_COMPARES, *(c for c in CHAMPS_FACULTATIFS if c in b.columns))
    x, y = _colonnes_nombres(a, noms), _colonnes_nombres(b, noms)
    return x, y, *_rangement(x, y)


def meme_liste(a: pd.DataFrame, b: pd.DataFrame) -> tuple[bool, str]:
    """La liste d'ordres recalculée par le juge est-elle celle du champion ? (mêmes lignes, mêmes prix, mêmes tailles,
    mêmes stops, mêmes motifs de sortie, mêmes spreads payés, mêmes marques « silence » ; l'ordre des lignes ne compte pas).
    Une liste sans colonne `silence` est lue comme une liste où aucun ordre n'est marqué."""
    manque = [c for c in (*CHAMPS_COMPARES, "motif") if c not in b.columns]
    if manque:
        return False, f"colonnes absentes de la liste du champion : {manque}"
    if len(a) != len(b):
        return False, f"{len(b)} ordres dans la liste du champion, {len(a)} en rejouant ses décisions"
    try:
        x, y, i, j = _face_a_face(a, b)
    except ValueError as e:
        return False, str(e)
    for c in x:
        egal = _egales(x[c][i], y[c][j])
        if not egal.all():
            return False, f"colonne « {c} » différente sur {int((~egal).sum())} ordres"
    autre = a["motif"].astype(str).to_numpy()[i] != b["motif"].astype(str).to_numpy()[j]
    if autre.any():
        return False, f"colonne « motif » différente sur {int(autre.sum())} ordres"
    vrai, dit = interdits.ordres_marques(a)[i], interdits.ordres_marques(b)[j]
    if (vrai != dit).any():
        return False, (f"marques « silence » fausses : {int((dit & ~vrai).sum())} ordres marqués qui n'ont traversé aucun silence de la source, "
                       f"{int((vrai & ~dit).sum())} ordres non marqués qui en ont traversé un")
    return True, f"{len(a)} ordres identiques"


def _groupes_du_champion(a: pd.DataFrame, b: pd.DataFrame, n: int) -> np.ndarray:
    """Groupe déclaré par la liste du champion `b` pour chacune des `n` décisions (`a` : la même liste, recalculée, où
    `groupe` est le rang de la décision). Une décision sans groupe déclaré forme un groupe à elle seule."""
    groupe = np.arange(n, dtype=np.int64)
    if "groupe" in b.columns:
        _, _, i, j = _face_a_face(a, b)
        try:
            codes, _ = pd.factorize(b["groupe"].to_numpy()[j])
        except (TypeError, ValueError):
            return groupe                          # groupes illisibles : chaque ordre compte pour une position
        rang = a["groupe"].to_numpy(np.int64)[i]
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
    `marche.limites`), `limite_plus_tot` (heure limite fournie avant celle du laboratoire), `silence_rapide` et `silence_tick` (masques des ordres qui ont traversé un silence imprévu)."""
    pm = marche.parametres_moteur()
    latence = int(marche.config()["latence_reference_ms"]) if latence_ms is None else int(latence_ms)
    o = dict(o)
    n = o["t_dec"].shape[0]
    fin_s = acces._s(fin)
    donnee = o.get("t_limite")
    o["t_limite"] = np.full(n, -1, np.int64)
    r1, r0, infos, garde = _resultat_vide(n), _resultat_vide(n), _infos_vides(), {}
    infos |= {k: np.zeros(n, bool) for k in ("non_admises", "limite_trop_tardive", "limite_plus_tot", "silence_rapide", "silence_tick")}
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
            infos["limite_plus_tot"][sel] = np.asarray(donnee)[sel] < lim["t_limite"]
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


def table_au_tick(res: dict, o: dict, fraction: np.ndarray, pris: np.ndarray, groupe: np.ndarray | None = None,
                  silence: np.ndarray | None = None) -> pd.DataFrame:
    """Liste d'ordres au format du juge du score, à partir du rejeu au tick. `silence` : ordres qui ont traversé un silence
    imprévu de la source (`_silences`) ; sans lui, pas de colonne."""
    idx = np.where(pris & (res["etat"] > 0))[0]
    sens = o["sens"][idx]
    ref, pe = res["prix_ref"][idx], res["prix_entree"][idx]
    stop = ref - sens * o["sl"][idx]
    df = pd.DataFrame({
        "groupe": idx if groupe is None else groupe[idx], "t_dec": o["t_dec"][idx], "t_entree": res["t_entree"][idx], "t_sortie": res["t_sortie"][idx],
        "sens": sens, "prix_entree": pe, "prix_sortie": res["prix_sortie"][idx], "fraction": fraction[idx], "frais_frac": 0.0,
        "sl_initial": stop, "sl_final": stop, "tp": ref + sens * o["tp"][idx], "ouvert_fin": res["etat"][idx] == 6,
        "motif": [MOTIFS_TICKS[int(e)] for e in res["etat"][idx]], "cout_spread_frac": 2.0 * res["demi_entree"][idx] / pe,
    })
    if silence is not None:
        df["silence"] = silence[idx]
    return df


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


def _entier(x, mini: int) -> int | None:
    """`x` s'il est un entier d'au moins `mini`, sinon None (absent, non fini, à virgule, texte)."""
    try:
        return int(x) if not isinstance(x, (bool, str)) and int(x) == x and x >= mini else None
    except (TypeError, ValueError, OverflowError):
        return None


def _entete(symbole: str, periodes: list, scenario: str, latence_ms, max_positions) -> tuple[dict, list[str]]:
    """(ce que la porte compare au champion, réglages invalides) ; complété par les empreintes dans `juger_fichiers`."""
    c, defauts = marche.config(), []
    latence, places = _entier(c["latence_reference_ms"] if latence_ms is None else latence_ms, 0), _entier(max_positions, 1)
    compte = {"indice": None, "levier_max": None}
    try:
        compte = score.compte_de(str(symbole))                # indice inconnu : refus, jamais un levier par défaut
    except (OSError, ValueError) as x:
        defauts.append(str(x))
    if places is None:
        defauts.append(f"réglage max_positions invalide : {max_positions}")
    if latence is None:
        defauts.append(f"délai d'exécution invalide : {latence_ms}")
    if not isinstance(scenario, str) or scenario not in couts.config()["scenarios"]:
        defauts.append(f"scénario de coûts inconnu : {scenario} (connus : {', '.join(couts.config()['scenarios'])})")
    return {"juge": "outils/rejouer_ticks.py", "symbole": symbole, **compte, "periode": [list(x) for x in periodes], "scenario": scenario,
            "latence_ms": latence, "reglages_de_reference": bool(not defauts and scenario == "base" and latence == int(c["latence_reference_ms"])),
            "dist_min": marche.parametres_moteur()["dist_min"], "max_positions": places}, defauts


def _refus(entete: dict, raisons: list[str]) -> tuple[dict, pd.DataFrame]:
    """Rapport d'un rejeu impossible : l'entrée est mal formée ou les données manquent."""
    return entete | {"memes_ordres_que_le_champion": False, "score_rapide": None, "score_au_tick": None, "part_gardee": None,
                     "tient_au_tick": False, "raisons": raisons}, pd.DataFrame()


def juger(symbole: str, periode, o: dict, fraction: np.ndarray, table_champion: pd.DataFrame, *, max_positions: int = 1,
          regard_controle: tuple | None = None, scenario: str = "base", latence_ms: int | None = None,
          empreinte_champion: str | None = None) -> tuple[dict, pd.DataFrame]:
    """Rejoue les décisions dans les deux moteurs et juge. Rend (rapport, liste d'ordres au tick).
    regard_controle : (étape, motif) si la période touche la zone de contrôle ; le juge y ajoute l'empreinte du champion
    (`empreinte_champion`, celle de son fichier ; à défaut, celle du contenu de la liste)."""
    periodes, defauts = _periodes_lues(periode)
    entete, defauts_reglages = _entete(symbole, periodes, scenario, latence_ms, max_positions)
    defauts += defauts_reglages
    try:
        o, fraction = _mettre_en_forme(o, fraction)
        defauts += _defauts_des_decisions(o, fraction)
    except (AttributeError, TypeError, ValueError) as x:
        defauts.append(f"décisions mal formées : {x}")
    if not isinstance(table_champion, pd.DataFrame):
        defauts.append("liste d'ordres du champion absente ou d'un autre type qu'un tableau")
    if regard_controle and not defauts:
        try:
            regard_controle = regard_du_champion(regard_controle, empreinte_champion or score.empreinte_table(table_champion))
        except ValueError as x:
            defauts.append(str(x))
    if defauts:
        return _refus(entete, defauts)
    debut, fin = min(a for a, _ in periodes), max(b for _, b in periodes)
    per = periodes if len(periodes) > 1 else periodes[0]
    latence = entete["latence_ms"]
    d_s, f_s = acces._s(debut), acces._s(fin)
    try:
        o, r1, r0, infos = rejouer_par_mois(symbole, debut, fin, o, scenario=scenario, latence_ms=latence,
                                            motif="rejeu au tick du champion", regard_controle=regard_controle)
    except FileNotFoundError as x:
        return _refus(entete, [f"données de marché absentes : {x}"])
    n = o["t_dec"].shape[0]
    dehors = int(((o["t_dec"] < d_s) | (o["t_dec"] >= f_s)).sum())
    table_rapide = moteur.vers_table(r1, o, fraction)
    table_rapide["silence"] = infos["silence_rapide"][table_rapide["groupe"].to_numpy(np.int64)]      # marché lu mois par mois : marques déjà calculées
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
    table_ticks = table_au_tick(r0, o, fraction, pris, groupe, infos["silence_tick"])
    sc_r = score.calculer(table_rapide, per, levier_max=entete["levier_max"], regard_controle=regard_controle)
    sc_t = score.calculer(table_ticks, per, levier_max=entete["levier_max"], regard_controle=regard_controle)
    # écart ordre par ordre (ordres exécutés par les deux moteurs), en spreads de l'ordre
    deux = (r1["etat"] > 0) & (r0["etat"] > 0)
    spread = 2.0 * np.where(r1["demi_entree"] > 0, r1["demi_entree"], np.nan)
    ecart = (s * (r1["prix_sortie"] - r1["prix_entree"]) - s * (r0["prix_sortie"] - r0["prix_entree"])) / spread
    e1 = np.where(r1["etat"] == 3, 2, np.where(r1["etat"] == 5, 4, r1["etat"]))
    e0 = np.where(r0["etat"] == 5, 4, r0["etat"])
    nd = int(deux.sum())
    non_admises, tardives = int(infos["non_admises"].sum()), int((infos["limite_trop_tardive"] & ~infos["non_admises"]).sum())
    plus_tot = int((infos["limite_plus_tot"] & ~infos["non_admises"]).sum())
    raisons = []
    if non_admises:
        premiere = _dt.datetime.fromtimestamp(int(o["t_dec"][np.argmax(infos["non_admises"])]), _dt.timezone.utc)
        raisons.append(f"{non_admises} décisions non admises (courtier fermé, source muette d'habitude à cette heure, ou durée qui ne "
                       f"tient pas avant la fin) ; la première : {premiere:%Y-%m-%d %H:%M:%S} UTC")
    if tardives:
        raisons.append(f"{tardives} heures limites (t_limite) plus tardives que celle du laboratoire")
    if plus_tot and not meme:
        raisons.append(f"{plus_tot} heures limites (t_limite) plus tôt que celle du laboratoire : le juge rejoue toujours avec la sienne ; pour sortir "
                       "plus tôt, raccourcir la durée (duree_max)")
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
        "limites_plus_tot": plus_tot,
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


def regard_du_champion(regard, empreinte: str) -> tuple | None:
    """Regard sur la zone de contrôle au nom d'un champion : (étape, « champion <12 caractères> : motif », empreinte de sa
    liste). Deux champions jugés le même jour font ainsi deux regards (outils/stabilite.py, `rang_du_regard`). Un regard
    déjà mis à ce nom, ou mal formé (le gardien le refusera), est rendu tel quel."""
    if not isinstance(regard, (tuple, list)) or len(regard) < 2 or not isinstance(regard[1], str) or not regard[1].strip():
        return regard
    nom = f"champion {empreinte[:12]}"
    return (regard[0], regard[1] if regard[1].startswith(nom) else f"{nom} : {regard[1].strip()}", empreinte)


def _plages_restantes(plages, lues) -> list[tuple[int, int]]:
    """Ce qui, dans `plages`, n'est pas encore couvert par `lues`."""
    reste = [(int(a), int(b)) for a, b in plages if b > a]
    for x, y in lues:
        reste = [p for a, b in reste for p in ((a, min(b, x)), (max(a, y), b)) if p[1] > p[0]]
    return reste


@contextlib.contextmanager
def un_seul_regard():
    """Pendant UN jugement, ce que le juge relit pour le même champion n'est inscrit qu'une fois au registre de la zone de contrôle.

    Le témoin note 400 tirages sur la même période : sans cela, chacun ouvrait un regard, donc un essai de plus au compteur. Le
    gardien reste devant chaque lecture (tous ses refus demeurent) ; seule l'inscription d'une plage que ce jugement a déjà fait
    inscrire est omise. Un jugement qui passe minuit garde le jour où il a commencé. Un regard sans empreinte de champion est toujours
    inscrit, et le jugement suivant repart de zéro."""
    inscrire, deja, jours = scelle.noter_regard_controle, {}, {}

    def une_fois(etape, motif, empreinte=None, plages=None) -> int:
        if empreinte is None or plages is None:
            return inscrire(etape, motif, empreinte, plages)
        lues = deja.get((etape, motif, empreinte))
        reste = {k: r for k, p in plages.items() if (r := _plages_restantes(p, (lues or {}).get(k, [])))}
        if lues is not None and not reste:
            return len(scelle.lire_registre()["regards_controle"])
        jour = jours.setdefault((etape, motif, empreinte), scelle._maintenant()[:10])
        n = inscrire(etape, motif, empreinte, reste or plages, jour)
        lues = deja.setdefault((etape, motif, empreinte), {})      # noté après l'inscription : une inscription refusée ne compte pas
        for k, r in reste.items():
            lues.setdefault(k, []).extend(r)
        return n

    scelle.noter_regard_controle = une_fois
    try:
        yield
    finally:
        scelle.noter_regard_controle = inscrire


def _sha256(chemin: Path) -> str | None:
    return hashlib.sha256(chemin.read_bytes()).hexdigest() if chemin.is_file() else None


def juger_fichiers(symbole: str, periode, decisions: Path, table: Path, **options) -> tuple[dict, pd.DataFrame]:
    decisions, table = Path(decisions), Path(table)
    try:
        (o, fraction), champion = lire_decisions(decisions), score.lire_table(table)
    except Exception as x:  # noqa: BLE001 — quel que soit le défaut du fichier donné, la réponse est un refus écrit
        periodes, defauts = _periodes_lues(periode)
        entete, reglages = _entete(symbole, periodes, options.get("scenario", "base"), options.get("latence_ms"), options.get("max_positions", 1))
        rapport, table_ticks = _refus(entete, [f"fichier illisible ou incomplet : {x}", *defauts, *reglages])
    else:
        with un_seul_regard():
            rapport, table_ticks = juger(symbole, periode, o, fraction, champion, empreinte_champion=_sha256(table), **options)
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
    try:
        periode = score.lire_periode(a.periode[0], a.periode[1], a.periodes)
    except (OSError, ValueError, TypeError) as x:
        periode = f"fichier de périodes illisible : {x}"          # refusée par le juge, avec cette raison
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
