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
  1. il rejoue lui-même les décisions dans le moteur rapide : la liste d'ordres obtenue doit être celle du champion
     (mêmes ordres, mêmes prix, mêmes tailles, mêmes stops) — sinon les décisions données ne sont pas les siennes ;
  2. il rejoue les mêmes décisions tick par tick, mois par mois, avec le demi-spread du laboratoire à chaque tick et
     la latence de référence (labo/config/moteur.json) ; les ticks passent par le gardien des données scellées ;
  3. une position à la fois (ou `--max-positions`) : une décision prise alors que la position exacte précédente est
     encore ouverte n'est pas rejouée, comme le ferait le bot ;
  4. il note les deux listes d'ordres avec le juge du score, sur la même période ;
  5. « tient_au_tick » : la liste rapide est bien celle du champion, le score exact n'est pas rejeté, il est
     positif, et il garde au moins PART_GARDEE du score rapide. Le score exact est celui qu'on annonce.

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
JOURS_DE_SUITE = 4          # jours du mois suivant lus pour finir les positions prises dans les dernières heures du mois
MOTIFS_TICKS = {1: "objectif", 2: "stop", 4: "temps", 5: "fin_seance", 6: "ouvert"}
CHAMPS_COMPARES = ("t_dec", "sens", "t_entree", "t_sortie", "prix_entree", "prix_sortie", "fraction", "sl_initial")


def _periodes(periode) -> list[tuple]:
    return [tuple(periode)] if isinstance(periode[0], str) else [tuple(x) for x in periode]


def lire_decisions(chemin: Path) -> tuple[dict, np.ndarray]:
    """Décisions du champion, triées par instant de décision. Rend (ordres, fraction)."""
    z = np.load(chemin)
    manque = [k for k in ("t_dec", "sens", "tp", "sl", "duree_max", "fraction") if k not in z.files]
    if manque:
        raise ValueError(f"décisions incomplètes : colonnes absentes {manque}")
    t_dec = np.asarray(z["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]
    ordre = np.argsort(t_dec, kind="stable")

    def col(nom, typ):
        return np.ascontiguousarray(np.broadcast_to(np.asarray(z[nom]), (n,)), dtype=typ)[ordre]

    o = {"t_dec": t_dec[ordre], "sens": col("sens", np.int64), "tp": col("tp", np.float64), "sl": col("sl", np.float64),
         "duree_max": col("duree_max", np.int64)}
    if "t_limite" in z.files:
        o["t_limite"] = col("t_limite", np.int64)
    return o, col("fraction", np.float64)


def meme_liste(a: pd.DataFrame, b: pd.DataFrame) -> tuple[bool, str]:
    """La liste d'ordres recalculée par le juge est-elle celle du champion ? (mêmes lignes, mêmes prix, mêmes tailles,
    mêmes stops)"""
    manque = [c for c in CHAMPS_COMPARES if c not in b.columns]
    if manque:
        return False, f"colonnes absentes de la liste du champion : {manque}"
    if len(a) != len(b):
        return False, f"{len(b)} ordres dans la liste du champion, {len(a)} en rejouant ses décisions"
    cles = ["t_dec", "sens", "t_entree", "prix_entree"]
    x = a.sort_values(cles, kind="stable").reset_index(drop=True)
    y = b.sort_values(cles, kind="stable").reset_index(drop=True)
    for c in CHAMPS_COMPARES:
        u, v = x[c].to_numpy(np.float64), y[c].to_numpy(np.float64)
        if not np.all(np.abs(u - v) <= TOLERANCE_PRIX * np.maximum(1.0, np.abs(u))):
            return False, f"colonne « {c} » différente sur {int((np.abs(u - v) > TOLERANCE_PRIX * np.maximum(1.0, np.abs(u))).sum())} ordres"
    return True, f"{len(a)} ordres identiques"


def _lire_mois(sym: str, y: int, m: int, motif: str, regard) -> tuple[np.ndarray, np.ndarray]:
    t, bid, ask, _ = acces.lire_ticks(sym, y, m, motif, regard_controle=regard)
    g, *_ = _filtrer(t, bid, ask, SEUIL_PIC)
    return t[g], 0.5 * (bid[g] + ask[g])


def _blocs(debut: str, fin: str) -> list[dict]:
    """Découpe [debut, fin) en blocs d'un mois civil. Les décisions de [d, f) (secondes) d'un bloc sont jouées sur le
    marché [iso_a, iso_b) : le mois et les premiers jours du mois suivant (pour finir les positions prises dans les
    dernières heures du mois), jamais au-delà de la période jugée."""
    d_s, f_s = acces._s(debut), acces._s(fin)
    jour_d, jour_f = _dt.date.fromisoformat(debut), _dt.date.fromisoformat(fin)
    blocs = []
    for (y, mo) in acces._mois_entre(d_s, f_s):
        suivant = _dt.date(y + (mo == 12), mo % 12 + 1, 1)
        d_mois, f_mois = acces._minuit(f"{y:04d}-{mo:02d}-01"), acces._minuit(suivant.isoformat())
        iso_a = max(_dt.date(y, mo, 1), jour_d)
        iso_b = min(suivant + _dt.timedelta(days=JOURS_DE_SUITE), jour_f)
        blocs.append({"y": y, "mo": mo, "d": max(d_mois, d_s), "f": min(f_mois, f_s), "f_mois": f_mois,
                      "iso_a": iso_a.isoformat(), "iso_b": iso_b.isoformat()})
    return blocs


def _rejouer_bloc(sym: str, m: dict, o: dict, bloc: dict, debut_s: int, fin_s: int, latence_ms: int, dist_min: float,
                  motif: str, regard, garde: dict):
    """Rejoue tick par tick les ordres `o` d'un bloc (un mois civil) sur le marché `m`, qui doit couvrir ce mois et
    les jours de suite. Rend (résultat au format du moteur rapide, nombre de ticks lus), ou (None, 0) sans ticks."""
    y, mo = bloc["y"], bloc["mo"]

    def lire(y_, m_):
        if (y_, m_) not in garde:
            garde.clear()                 # un seul mois gardé : le « mois suivant » d'un bloc est le mois du bloc d'après
            garde[(y_, m_)] = _lire_mois(sym, y_, m_, motif, regard)
        return garde[(y_, m_)]

    try:
        t, mid = lire(y, mo)
    except FileNotFoundError:
        return None, 0
    # les premiers jours du mois suivant, pour finir les positions prises dans les dernières heures du mois
    if bloc["f_mois"] < fin_s:
        y2, m2 = (y + 1, 1) if mo == 12 else (y, mo + 1)
        try:
            t2, mid2 = lire(y2, m2)
            k = int(np.searchsorted(t2, (bloc["f_mois"] + JOURS_DE_SUITE * 86400) * 1000))
            t, mid = np.concatenate([t, t2[:k]]), np.concatenate([mid, mid2[:k]])
        except (FileNotFoundError, scelle.AccesScelleRefuse, scelle.AccesControleRefuse):
            pass
    a, b = np.searchsorted(t, debut_s * 1000, side="left"), np.searchsorted(t, fin_s * 1000, side="left")
    t, mid = t[a:b], mid[a:b]
    if t.shape[0] == 0:
        return None, 0
    # demi-spread du compte visé à chaque tick : celui de sa seconde dans le marché du laboratoire
    sec_t = t // 1000
    idx = np.minimum(np.searchsorted(m["sec"], sec_t), m["sec"].shape[0] - 1)
    exact = m["sec"][idx] == sec_t
    idx[~exact] = np.maximum(idx[~exact] - 1, 0)
    demi_t = np.ascontiguousarray(m["demi"][idx], dtype=np.float64)
    r = moteur_ticks.simuler_ticks(t, mid, demi_t, o, latence_ms=latence_ms, dist_min=dist_min)
    ie = np.maximum(np.searchsorted(t, r["t_entree_ms"], side="right") - 1, 0)      # tick d'exécution de l'entrée
    return {"etat": r["etat"], "t_entree": r["t_entree_ms"] // 1000, "t_sortie": r["t_sortie_ms"] // 1000,
            "prix_entree": r["prix_entree"], "prix_sortie": r["prix_sortie"], "prix_ref": r["prix_ref"],
            "demi_entree": np.where(r["etat"] > 0, demi_t[ie], 0.0)}, int(t.shape[0])


def _resultat_vide(n: int) -> dict:
    return {"etat": np.zeros(n, np.int8), "t_entree": np.zeros(n, np.int64), "prix_entree": np.zeros(n),
            "t_sortie": np.zeros(n, np.int64), "prix_sortie": np.zeros(n), "prix_ref": np.zeros(n), "demi_entree": np.zeros(n)}


def rejouer_au_tick(sym: str, m: dict, o: dict, debut_s: int, fin_s: int, latence_ms: int, dist_min: float,
                    motif: str, regard=None) -> tuple[dict, dict]:
    """Rejoue les ordres `o` tick par tick sur un marché `m` qui couvre toute la période. Rend (résultat au format du
    moteur rapide, renseignements).

    Les ticks sont lus mois par mois (seuls les mois qui ont des décisions) et coupés à [debut_s, fin_s) : comme dans
    le moteur rapide, une position encore ouverte à la fin de la période est une position laissée ouverte."""
    res = _resultat_vide(o["t_dec"].shape[0])
    infos = {"mois_rejoues": [], "ticks_lus": 0, "mois_sans_ticks": []}
    garde: dict = {}
    for (y, mo) in acces._mois_entre(debut_s, fin_s):
        d_mois = acces._minuit(f"{y:04d}-{mo:02d}-01")
        f_mois = acces._minuit(f"{y + (mo == 12):04d}-{mo % 12 + 1:02d}-01")
        sel = np.where((o["t_dec"] >= max(d_mois, debut_s)) & (o["t_dec"] < min(f_mois, fin_s)))[0]
        if sel.shape[0] == 0:
            continue
        r, lus = _rejouer_bloc(sym, m, {k: v[sel] for k, v in o.items()}, {"y": y, "mo": mo, "f_mois": f_mois},
                               debut_s, fin_s, latence_ms, dist_min, motif, regard, garde)
        if r is None:
            infos["mois_sans_ticks"].append(f"{y:04d}-{mo:02d}")
            continue
        for k in res:
            res[k][sel] = r[k]
        infos["mois_rejoues"].append(f"{y:04d}-{mo:02d}")
        infos["ticks_lus"] += lus
    return res, infos


def rejouer_par_mois(symbole: str, debut: str, fin: str, o: dict, *, scenario: str = "base", latence_ms: int | None = None,
                     motif: str = "rejeu au tick", regard_controle: tuple | None = None) -> tuple[dict, dict, dict, dict]:
    """Rejoue les décisions `o` de [debut, fin) dans les deux moteurs, mois par mois (mémoire bornée).

    Rend (ordres complétés de leur heure limite, résultat du moteur rapide, résultat du moteur exact au tick,
    renseignements). Le marché d'un instant ne dépend pas de la période lue (ancrage mensuel de labo/marche.py) :
    le résultat est exactement celui d'une lecture du marché en une seule fois (piège D27)."""
    pm = marche.parametres_moteur()
    latence = int(marche.config()["latence_reference_ms"]) if latence_ms is None else int(latence_ms)
    o = dict(o)
    n = o["t_dec"].shape[0]
    d_s, f_s = acces._s(debut), acces._s(fin)
    limite_donnee = "t_limite" in o
    if not limite_donnee:
        o["t_limite"] = np.full(n, -1, np.int64)
    r1, r0 = _resultat_vide(n), _resultat_vide(n)
    infos = {"mois_rejoues": [], "ticks_lus": 0, "mois_sans_ticks": []}
    garde: dict = {}
    for bloc in _blocs(debut, fin):
        sel = np.where((o["t_dec"] >= bloc["d"]) & (o["t_dec"] < bloc["f"]))[0]
        if sel.shape[0] == 0:
            continue
        m = marche.charger(symbole, bloc["iso_a"], bloc["iso_b"], scenario=scenario, motif=motif, regard_controle=regard_controle)
        if not limite_donnee:
            o["t_limite"][sel] = marche.limites(m, o["t_dec"][sel], symbole)["t_limite"]
        o_b = {k: v[sel] for k, v in o.items()}
        r = moteur.simuler(m, o_b, **pm)
        for k in r1:
            r1[k][sel] = r[k]
        r, lus = _rejouer_bloc(symbole, m, o_b, bloc, d_s, f_s, latence, pm["dist_min"], motif, regard_controle, garde)
        nom = f"{bloc['y']:04d}-{bloc['mo']:02d}"
        if r is None:
            infos["mois_sans_ticks"].append(nom)
            continue
        for k in r0:
            r0[k][sel] = r[k]
        infos["mois_rejoues"].append(nom)
        infos["ticks_lus"] += lus
    return o, r1, r0, infos


def une_position_a_la_fois(t_dec: np.ndarray, t_sortie: np.ndarray, execute: np.ndarray, max_positions: int = 1) -> np.ndarray:
    """Décisions rejouées : à l'instant de la décision, moins de `max_positions` positions exactes sont encore ouvertes
    (même règle que labo/moteur.py : une position fermée dans la seconde de la décision est encore ouverte)."""
    pris = np.zeros(t_dec.shape[0], bool)
    sorties: list = []
    for i in np.argsort(t_dec, kind="stable"):
        if not execute[i]:
            continue
        while sorties and sorties[0] < t_dec[i]:
            heapq.heappop(sorties)
        if len(sorties) < max_positions:
            pris[i] = True
            heapq.heappush(sorties, int(t_sortie[i]))
    return pris


def table_au_tick(res: dict, o: dict, fraction: np.ndarray, pris: np.ndarray) -> pd.DataFrame:
    """Liste d'ordres au format du juge du score, à partir du rejeu au tick."""
    idx = np.where(pris & (res["etat"] > 0))[0]
    sens = o["sens"][idx]
    ref, pe = res["prix_ref"][idx], res["prix_entree"][idx]
    stop = ref - sens * o["sl"][idx]
    return pd.DataFrame({
        "groupe": idx, "t_dec": o["t_dec"][idx], "t_entree": res["t_entree"][idx], "t_sortie": res["t_sortie"][idx],
        "sens": sens, "prix_entree": pe, "prix_sortie": res["prix_sortie"][idx], "fraction": fraction[idx], "frais_frac": 0.0,
        "sl_initial": stop, "sl_final": stop, "tp": ref + sens * o["tp"][idx], "ouvert_fin": res["etat"][idx] == 6,
        "motif": [MOTIFS_TICKS[int(e)] for e in res["etat"][idx]], "cout_spread_frac": 2.0 * res["demi_entree"][idx] / pe,
    })


def _resume(sc: dict) -> dict:
    cles = ("verdict", "score", "croissance_jour_pb", "gain_jour_moyen_pb", "n_jours", "n_trades", "trades_par_jour",
            "gagnants_par_jour", "win_rate", "gain_moyen_pb", "perte_moyenne_pb", "frais_spread_par_trade_pb",
            "part_journees_gagnantes", "perte_max", "raisons")
    return {k: sc.get(k) for k in cles if k in sc}


def juger(symbole: str, periode, o: dict, fraction: np.ndarray, table_champion: pd.DataFrame, *, max_positions: int = 1,
          regard_controle: tuple | None = None, scenario: str = "base", latence_ms: int | None = None) -> tuple[dict, pd.DataFrame]:
    """Rejoue les décisions dans les deux moteurs et juge. Rend (rapport, liste d'ordres au tick)."""
    periodes = _periodes(periode)
    debut, fin = min(a for a, _ in periodes), max(b for _, b in periodes)
    per = periodes if len(periodes) > 1 else periodes[0]
    motif = "rejeu au tick du champion"
    pm = marche.parametres_moteur()
    latence = int(marche.config()["latence_reference_ms"]) if latence_ms is None else int(latence_ms)
    d_s, f_s = acces._s(debut), acces._s(fin)
    o, r1, r0, infos = rejouer_par_mois(symbole, debut, fin, o, scenario=scenario, latence_ms=latence, motif=motif,
                                        regard_controle=regard_controle)
    dehors = int(((o["t_dec"] < d_s) | (o["t_dec"] >= f_s)).sum())
    table_rapide = moteur.vers_table(r1, o, fraction)
    meme, detail = meme_liste(table_rapide, table_champion)
    if dehors:
        meme, detail = False, f"{dehors} décisions en dehors de la période jugée"
    pris = une_position_a_la_fois(o["t_dec"], r0["t_sortie"], r0["etat"] > 0, max_positions)
    table_ticks = table_au_tick(r0, o, fraction, pris)
    sc_r = score.calculer(table_rapide, per)
    sc_t = score.calculer(table_ticks, per)
    # 3. écart ordre par ordre (ordres exécutés par les deux moteurs), en spreads de l'ordre
    s = o["sens"]
    deux = (r1["etat"] > 0) & (r0["etat"] > 0)
    spread = 2.0 * np.where(r1["demi_entree"] > 0, r1["demi_entree"], np.nan)
    ecart = (s * (r1["prix_sortie"] - r1["prix_entree"]) - s * (r0["prix_sortie"] - r0["prix_entree"])) / spread
    e1 = np.where(r1["etat"] == 3, 2, np.where(r1["etat"] == 5, 4, r1["etat"]))
    e0 = np.where(r0["etat"] == 5, 4, r0["etat"])
    nd = int(deux.sum())
    raisons = []
    if not meme:
        raisons.append("les décisions données ne redonnent pas la liste d'ordres du champion : " + detail)
    if infos["mois_sans_ticks"]:
        raisons.append(f"mois sans ticks : {infos['mois_sans_ticks']}")
    if sc_t.get("verdict") != "OK":
        raisons.append(f"score au tick : {sc_t.get('verdict')} {sc_t.get('raisons') or ''}".strip())
    elif not (sc_t["score"] > 0):
        raisons.append(f"score au tick négatif ou nul : {sc_t['score']:.3f} pb/j")
    elif sc_r.get("verdict") != "OK" or not (sc_t["score"] >= PART_GARDEE * sc_r["score"]):
        raisons.append(f"le score au tick ({sc_t['score']:.3f} pb/j) garde moins de {PART_GARDEE:.0%} du score rapide "
                       f"({sc_r.get('score')} pb/j)")
    part = (sc_t["score"] / sc_r["score"]) if (sc_t.get("score") is not None and sc_r.get("score") and sc_r["score"] > 0) else None
    rapport = {
        "juge": "outils/rejouer_ticks.py", "symbole": symbole, "periode": [list(x) for x in periodes], "scenario": scenario,
        "latence_ms": latence, "dist_min": pm["dist_min"], "max_positions": int(max_positions),
        "n_decisions": int(o["t_dec"].shape[0]), "ordres_rapides": int((r1["etat"] > 0).sum()),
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
        "mois_rejoues": infos["mois_rejoues"], "ticks_lus": infos["ticks_lus"], "mois_sans_ticks": infos["mois_sans_ticks"],
        "seuils": {"part_gardee": PART_GARDEE}, "tient_au_tick": not raisons, "raisons": raisons,
    }
    return rapport, table_ticks


def juger_fichiers(symbole: str, periode, decisions: Path, table: Path, **options) -> tuple[dict, pd.DataFrame]:
    o, fraction = lire_decisions(Path(decisions))
    rapport, table_ticks = juger(symbole, periode, o, fraction, score.lire_table(table), **options)
    rapport["sha256_decisions"] = hashlib.sha256(Path(decisions).read_bytes()).hexdigest()
    rapport["sha256_champion"] = hashlib.sha256(Path(table).read_bytes()).hexdigest()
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
