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

Une stratégie n'a de mérite que si elle bat nettement les DEUX témoins : un objectif minuscule avec un stop immense
donne un win rate énorme au témoin aussi.

    python outils/temoin.py --symbole USTEC --periode 2021-01-01 2025-12-01 --decisions d.npz --table t.parquet \
           --etape 4 --sortie rapports/etape4/temoin.json
    (d.npz : t_dec, sens, tp, sl, duree_max, fraction — les décisions réellement prises ; t.parquet : leurs ordres exécutés)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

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


def tirer(marche: dict, ordres: dict, jours: np.ndarray, *, fraction, parametres_moteur: dict, periode,
          n_tirages: int = N_TIRAGES_MIN, graine: int = stats.GRAINE, mode: str = "jour_et_sens", table=None) -> dict:
    """Rejoue les ordres avec des entrées au hasard.

    ordres            : ceux réellement pris par la stratégie (t_dec, sens, tp, sl, duree_max, t_limite facultatif) ;
    jours             : journées de séance où l'on peut tirer (celles présentes dans les données) ;
    fraction          : taille de chaque ordre (obligatoire : un nombre, ou une valeur par ordre) ;
    parametres_moteur : réglages du moteur de la stratégie (obligatoire : labo.marche.parametres_moteur()) ;
    periode           : période du juge du score, la même que pour la stratégie ;
    table             : table des ordres exécutés de la stratégie (facultatif) : les tailles données sont vérifiées
                        contre elle.
    """
    if mode not in MODES:
        raise ValueError(f"mode inconnu : {mode}")
    if not isinstance(parametres_moteur, dict) or not {"gliss_marche", "dist_min"} <= set(parametres_moteur):
        raise ValueError("temoin.tirer : parametres_moteur doit donner gliss_marche et dist_min (ceux de la stratégie)")
    rng = np.random.default_rng(graine)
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
        cle = {(int(a), int(b)): float(c) for a, b, c in zip(t_dec, sens0, frac)}
        for a, b, c in zip(table["t_dec"].to_numpy(np.int64), table["sens"].to_numpy(np.int64), table["fraction"].to_numpy(np.float64)):
            f = cle.get((int(a), int(b)))
            if f is None or abs(f - c) > 1e-9 * max(1.0, abs(c)):
                raise ValueError("temoin.tirer : les tailles données ne sont pas celles de la table de la stratégie")
    fuseau = fuseau_de(marche)
    j0, inv = np.unique(jour_de_seance(t_dec), return_inverse=True)
    debut_jours = _debut_journee(jours)
    scores = np.full(n_tirages, np.nan)
    croissances = np.full(n_tirages, np.nan)
    wr = np.full(n_tirages, np.nan)
    gains = np.full(n_tirages, np.nan)
    n_exec = np.zeros(n_tirages)
    n_hors = np.zeros(n_tirages)
    for b in range(n_tirages):
        if j0.shape[0] <= jours.shape[0]:
            cible = rng.permutation(jours.shape[0])[:j0.shape[0]]          # chaque journée d'origine part vers une journée différente
        else:
            cible = rng.integers(0, jours.shape[0], size=j0.shape[0])
        t_new = replacer(t_dec, debut_jours[cible[inv]], fuseau)
        sens = rng.choice(np.array([-1, 1]), size=n) if mode == "jour_et_sens" else sens0
        ordre = np.argsort(t_new, kind="stable")
        o = {"t_dec": t_new[ordre], "sens": np.asarray(sens)[ordre],
             "tp": np.broadcast_to(np.asarray(ordres["tp"], dtype=np.float64), (n,))[ordre],
             "sl": np.broadcast_to(np.asarray(ordres["sl"], dtype=np.float64), (n,))[ordre]}
        if "duree_max" in ordres:
            o["duree_max"] = np.broadcast_to(np.asarray(ordres["duree_max"]), (n,))[ordre]
        frac_b = frac[ordre]
        if "symbole" in marche:
            # marché du laboratoire : mêmes règles d'admission et même heure limite que pour la stratégie
            from labo import marche as _marche
            lim = _marche.limites(marche, o["t_dec"], marche["symbole"])
            admis = lim["admis"](o["duree_max"] if "duree_max" in o else 0)
            n_hors[b] = float((~admis).sum())
            o = {k: v[admis] for k, v in o.items()}
            o["t_limite"] = lim["t_limite"][admis]
            frac_b = frac_b[admis]
        elif "t_limite" in ordres:
            ecart_lim = np.broadcast_to(np.asarray(ordres["t_limite"], dtype=np.int64), (n,)) - t_dec
            o["t_limite"] = (t_new + ecart_lim)[ordre]
        res = moteur.simuler(marche, o, sans_limite="t_limite" not in o, **parametres_moteur)
        tab = moteur.vers_table(res, o, fraction=frac_b)
        # un témoin n'est pas un candidat : ni contrôle des interdits ni plafond de levier (ses ordres peuvent se chevaucher)
        sc = score.calculer(tab, periode, controle_interdits=False, levier_max=float("inf"))
        if sc.get("verdict") in ("OK", "TROP_COURT"):
            scores[b] = sc["score"] if sc.get("score") is not None else sc.get("score_indicatif", np.nan)
            croissances[b] = sc.get("croissance_jour_pb", np.nan)
            wr[b] = sc.get("win_rate", np.nan)
            gains[b] = sc.get("gain_jour_moyen_pb", np.nan)
            n_exec[b] = sc.get("n_trades", 0)
    return {"mode": mode, "scores": scores, "croissances_pb": croissances, "win_rates": wr, "gains_moyens_pb": gains,
            "n_trades": n_exec, "n_hors_fenetre": n_hors, "n_tirages": int(n_tirages), "fuseau": fuseau}


def _un_temoin(c: float, t: dict) -> dict:
    v = t["croissances_pb"][np.isfinite(t["croissances_pb"])]
    valide = bool(t["n_tirages"] >= N_TIRAGES_MIN and v.shape[0] >= PART_TIRAGES_VALIDES * t["n_tirages"])
    if v.shape[0] == 0:
        return {"mode": t.get("mode"), "valide": False, "p_valeur": 1.0, "n_tirages": 0}
    return {"mode": t.get("mode"), "valide": valide, "p_valeur": stats.p_valeur_temoin(c, v),
            "croissance_moyenne_pb": float(v.mean()), "croissance_q95_pb": float(np.quantile(v, 0.95)),
            "croissance_max_pb": float(v.max()), "win_rate_moyen": float(np.nanmean(t["win_rates"])),
            "trades_moyens": float(np.mean(t["n_trades"])), "ordres_hors_fenetre_moyens": float(np.mean(t["n_hors_fenetre"])),
            "n_tirages": int(v.shape[0])}


def juger(score_strategie: dict, temoin_sens: dict, temoin_jour: dict) -> dict:
    """Compare la stratégie aux deux témoins (« jour_et_sens » puis « jour_seul ») : elle doit battre les deux."""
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
    a, b = _un_temoin(float(c), temoin_sens), _un_temoin(float(c), temoin_jour)
    p = max(a["p_valeur"], b["p_valeur"])
    q95 = max(a.get("croissance_q95_pb", np.inf), b.get("croissance_q95_pb", np.inf))
    valides = a["valide"] and b["valide"]
    return {
        "bat_le_hasard": bool(valides and p < SEUIL_P and float(s) > 0 and float(c) > q95),
        "p_valeur": float(p),
        "temoins_valides": bool(valides),
        "gain_strategie_pb": float(c),
        "gain_temoin_moyen_pb": max(a.get("croissance_moyenne_pb", np.nan), b.get("croissance_moyenne_pb", np.nan)),
        "gain_temoin_q95_pb": float(q95),
        "win_rate_strategie": score_strategie.get("win_rate"),
        "win_rate_temoin_moyen": a.get("win_rate_moyen"),
        "avantage_win_rate": (score_strategie.get("win_rate") or 0.0) - (a.get("win_rate_moyen") or 0.0),
        "n_tirages": int(min(a["n_tirages"], b["n_tirages"])),
        "jour_et_sens": a, "jour_seul": b,
    }


def juger_fichiers(symbole: str, periode, decisions: Path, table: Path, n_tirages: int = N_TIRAGES_MIN,
                   regard_controle: tuple | None = None, scenario: str = "base") -> dict:
    """Charge le marché, note la stratégie avec le juge du score, tire les deux témoins (graines figées) et juge."""
    from labo import marche as _marche
    periodes = [tuple(periode)] if isinstance(periode[0], str) else [tuple(x) for x in periode]
    debut, fin = min(a for a, _ in periodes), max(b for _, b in periodes)
    m = _marche.charger(symbole, debut, fin, scenario=scenario, motif="témoin au hasard", regard_controle=regard_controle)
    jours = _marche.journees(m)
    jours = jours[np.isin(jours, score.journees(periodes))]
    z = np.load(decisions)
    ordres = {k: z[k] for k in ("t_dec", "sens", "tp", "sl", "duree_max") if k in z.files}
    tab = score.lire_table(table)
    sc = score.calculer(tab, periodes if len(periodes) > 1 else periodes[0])
    commun = dict(fraction=z["fraction"], parametres_moteur=_marche.parametres_moteur(),
                  periode=periodes if len(periodes) > 1 else periodes[0], n_tirages=int(n_tirages), table=tab)
    a = tirer(m, ordres, jours, mode="jour_et_sens", graine=stats.GRAINE, **commun)
    b = tirer(m, ordres, jours, mode="jour_seul", graine=stats.GRAINE + 1, **commun)
    res = juger(sc, a, b)
    res.update({"juge": "outils/temoin.py", "symbole": symbole, "periode": [list(x) for x in periodes], "scenario": scenario,
                "score_strategie": sc.get("score"), "verdict_du_score": sc.get("verdict"), "raisons_du_score": sc.get("raisons", []),
                "sha256_decisions": hashlib.sha256(Path(decisions).read_bytes()).hexdigest(),
                "sha256_champion": hashlib.sha256(Path(table).read_bytes()).hexdigest()})
    return res


def main() -> int:
    from outils import empreintes
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--symbole", required=True)
    p.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=(None, None))
    p.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    p.add_argument("--decisions", required=True, help="fichier .npz des décisions prises (t_dec, sens, tp, sl, duree_max, fraction)")
    p.add_argument("--table", required=True, help="liste des ordres exécutés de la stratégie")
    p.add_argument("--etape", type=int, required=True)
    p.add_argument("--tirages", type=int, default=N_TIRAGES_MIN)
    p.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    periode = score.lire_periode(a.periode[0], a.periode[1], a.periodes)
    res = juger_fichiers(a.symbole, periode, Path(a.decisions), Path(a.table), a.tirages,
                         (a.etape, a.regard_controle) if a.regard_controle else None)
    res["etape"] = a.etape
    res["empreinte_juges"] = empreintes.empreinte_globale()
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print("BAT LE HASARD" if res["bat_le_hasard"] else "NE BAT PAS LE HASARD", json.dumps({"p_valeur": res["p_valeur"]}))
    return 0 if res["bat_le_hasard"] else 1


if __name__ == "__main__":
    sys.exit(main())
