"""JUGE — le score du projet ScalpIA (§3), construit en premier, testé, puis figé par empreinte SHA-256.

    Gain du jour = nombre de trades × (win rate × gain moyen − (1 − win rate) × perte moyenne − frais)

Définition exacte utilisée ici (tous les montants sont en fraction du capital du début de journée) :

  * rendement d'un ordre     r = fraction × ( sens × (prix_sortie − prix_entree) / prix_entree − frais_frac )
        - prix_entree / prix_sortie sont les prix réellement exécutés (ask à l'achat, bid à la vente :
          le spread et le slippage y sont déjà) ; frais_frac = commission + swap + frais divers, en fraction du notionnel ;
        - fraction = notionnel de l'ordre / capital (la règle de taille fait partie de ce qui est jugé).
  * un trade découpé en plusieurs ordres (même `groupe`) compte pour UN trade : on additionne ses ordres ;
  * un trade est gagnant si son rendement net est > 0 (après spread, commission, slippage et swap) ;
  * une position encore ouverte à la fin est valorisée au dernier prix : si elle perd, c'est une perte ;
  * gain du jour d = somme des rendements des trades clôturés pendant la journée de séance d ;
    les journées sans trade comptent pour 0 ; capital réinvesti : capital(d+1) = capital(d) × (1 + gain du jour d).

  SCORE = borne basse à 5 % (bootstrap stationnaire) de la moyenne des gains du jour, en points de base (pb) du capital.
  À score équivalent (écart dans le bruit), la version qui fait le plus de trades gagnants par jour l'emporte.

On vérifie l'identité  moyenne(gain du jour) = N/jour × (WR × G − (1 − WR) × P)  avec G et P nets de frais,
et on publie aussi la décomposition brute : gain brut moyen, frais moyens (spread + autres) par trade.

Format de la table des ordres (pandas DataFrame, une ligne par ordre exécuté) :
    groupe (int) · t_entree, t_sortie (secondes Unix UTC) · sens (+1 / −1) · prix_entree, prix_sortie
    fraction · frais_frac (défaut 0) · sl_initial, sl_final (prix du stop) · tp (prix, facultatif)
    ouvert_fin (bool, défaut False) · motif (texte, facultatif) · cout_spread_frac (facultatif : spread payé,
    en fraction du notionnel, pour la décomposition des frais)

Le juge REFUSE (verdict « REJET », score absent) toute liste d'ordres qui contient une pratique interdite (§6).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import interdits, stats  # noqa: E402
from outils.temps import date_iso, jour_de_seance  # noqa: E402

COLONNES = ["groupe", "t_entree", "t_sortie", "sens", "prix_entree", "prix_sortie", "fraction", "sl_initial"]
CAPITAL_REFERENCE = 2000.0
PB = 1e4


def _rendements_ordres(tr: pd.DataFrame) -> np.ndarray:
    frais = tr["frais_frac"].to_numpy(np.float64) if "frais_frac" in tr else 0.0
    brut = tr["sens"].to_numpy(np.float64) * (tr["prix_sortie"].to_numpy(np.float64) - tr["prix_entree"].to_numpy(np.float64)) \
        / tr["prix_entree"].to_numpy(np.float64)
    return tr["fraction"].to_numpy(np.float64) * (brut - frais)


def gains_du_jour(tr: pd.DataFrame, jours) -> tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    """Renvoie (jours triés, gain de chaque jour, table des trades regroupés)."""
    jours = np.unique(np.asarray(jours, dtype=np.int64))
    if len(tr) == 0:
        return jours, np.zeros(jours.shape[0]), pd.DataFrame(columns=["groupe", "r", "t_sortie", "jour", "n_ordres"])
    r = _rendements_ordres(tr)
    g = pd.DataFrame({"groupe": tr["groupe"].to_numpy(), "r": r, "t_sortie": tr["t_sortie"].to_numpy(np.int64),
                      "t_entree": tr["t_entree"].to_numpy(np.int64)})
    tg = g.groupby("groupe", sort=False).agg(r=("r", "sum"), t_sortie=("t_sortie", "max"),
                                             t_entree=("t_entree", "min"), n_ordres=("r", "size")).reset_index()
    tg["jour"] = jour_de_seance(tg["t_sortie"].to_numpy(np.int64))
    tous = np.union1d(jours, tg["jour"].to_numpy(np.int64))
    somme = tg.groupby("jour")["r"].sum()
    gj = np.zeros(tous.shape[0])
    pos = np.searchsorted(tous, somme.index.to_numpy(np.int64))
    gj[pos] = somme.to_numpy()
    return tous, gj, tg


def calculer(tr: pd.DataFrame, jours, capital: float = CAPITAL_REFERENCE, controle_interdits: bool = True,
             detail: bool = False) -> dict:
    """Calcule le score et toutes les mesures. `jours` : identifiants des journées de séance de la période testée."""
    manquantes = [c for c in COLONNES if c not in tr.columns]
    if manquantes:
        return {"verdict": "REJET", "raisons": [f"colonnes manquantes : {manquantes}"], "score": None}
    infractions = interdits.controler(tr) if controle_interdits else []
    if infractions:
        return {"verdict": "REJET", "raisons": infractions, "score": None, "n_ordres": int(len(tr))}
    tous, gj, tg = gains_du_jour(tr, jours)
    nj = int(tous.shape[0])
    if nj < 2:
        return {"verdict": "REJET", "raisons": ["moins de deux journées de séance"], "score": None}
    nt = int(len(tg))
    r = tg["r"].to_numpy(np.float64) if nt else np.zeros(0)
    gagnants = r > 0
    wr = float(gagnants.mean()) if nt else float("nan")
    g_moy = float(r[gagnants].mean()) if gagnants.any() else 0.0
    p_moy = float(-r[~gagnants].mean()) if (~gagnants).any() else 0.0
    moyenne = float(gj.mean())
    identite = (nt / nj) * (wr * g_moy - (1 - wr) * p_moy) if nt else 0.0
    bb = stats.borne_basse(gj)
    bas, haut = stats.intervalle(gj)
    capital_cumule = np.cumprod(1.0 + gj)
    sommet = np.maximum.accumulate(np.concatenate([[1.0], capital_cumule]))[1:]
    dd = float((capital_cumule / sommet - 1.0).min())
    wr_eq = p_moy / (g_moy + p_moy) if (g_moy + p_moy) > 0 else float("nan")
    # décomposition brute / frais
    frais_autres = (tr["fraction"] * tr["frais_frac"]).sum() / nt if ("frais_frac" in tr and nt) else 0.0
    frais_spread = (tr["fraction"] * tr["cout_spread_frac"]).sum() / nt if ("cout_spread_frac" in tr and nt) else float("nan")
    # concentration
    if nt:
        tri = np.sort(r)[::-1]
        k = max(1, int(round(0.05 * nt)))
        k1 = max(1, int(round(0.01 * nt)))
        gain_total = r.sum()
        sans_top_trades = float((gain_total - tri[:k].sum()) / nj)
        sans_top1_trades = float((gain_total - tri[:k1].sum()) / nj)
    else:
        sans_top_trades = 0.0
        sans_top1_trades = 0.0
    kj = max(1, int(round(0.05 * nj)))
    sans_top_jours = float((gj.sum() - np.sort(gj)[::-1][:kj].sum()) / nj)
    res = {
        "verdict": "OK",
        "score": bb * PB,                                    # pb du capital par jour, estimation prudente
        "unite_score": "points de base du capital par jour (borne basse 5 %)",
        "gain_jour_moyen_pb": moyenne * PB,
        "gain_jour_ic90_pb": [bas * PB, haut * PB],
        "identite_formule_pb": identite * PB,
        "n_jours": nj,
        "n_trades": nt,
        "n_ordres": int(len(tr)),
        "trades_par_jour": nt / nj,
        "gagnants_par_jour": float(gagnants.sum()) / nj,
        "win_rate": wr,
        "gain_moyen_pb": g_moy * PB,
        "perte_moyenne_pb": p_moy * PB,
        "win_rate_equilibre": wr_eq,
        "ecart_win_rate": (wr - wr_eq) if nt else float("nan"),
        "frais_spread_par_trade_pb": float(frais_spread) * PB if np.isfinite(frais_spread) else None,
        "frais_autres_par_trade_pb": float(frais_autres) * PB,
        "part_journees_gagnantes": float((gj > 0).mean()),
        "part_journees_perdantes": float((gj < 0).mean()),
        "part_journees_sans_trade": float(1.0 - np.isin(tous, tg["jour"].to_numpy(np.int64)).mean()) if nt else 1.0,
        "sharpe_jour": stats.sharpe(gj),
        "sharpe_annuel": stats.sharpe(gj) * np.sqrt(252.0) if nj > 2 else float("nan"),
        "croissance_log_jour_pb": float(np.log1p(np.maximum(gj, -0.999999)).mean()) * PB,
        "perte_max": dd,
        "pire_jour_pb": float(gj.min()) * PB,
        "meilleur_jour_pb": float(gj.max()) * PB,
        "gain_jour_sans_1pct_meilleurs_trades_pb": sans_top1_trades * PB,
        "gain_jour_sans_5pct_meilleurs_trades_pb": sans_top_trades * PB,
        "gain_jour_sans_5pct_meilleurs_jours_pb": sans_top_jours * PB,
        "p_moyenne_nulle": stats.p_moyenne_positive(gj),
        "capital_reference": capital,
        "gain_jour_moyen_usd": moyenne * capital,
        "gain_jour_prudent_usd": bb * capital,
        "premier_jour": date_iso(tous[0]),
        "dernier_jour": date_iso(tous[-1]),
    }
    if detail:
        res["_jours"] = tous
        res["_gains"] = gj
        res["_trades"] = tg
    return res


def departager(a: dict, b: dict, comparaison: dict | None = None) -> str:
    """Règle figée pour choisir entre deux versions jugées sur les mêmes journées.

    'a' si a est meilleur, 'b' sinon. On garde b (le champion en place) sauf si a fait mieux au-delà du bruit ;
    si l'écart est dans le bruit et que le score de a n'est pas plus bas, a ne l'emporte que s'il fait plus
    de trades gagnants par jour (règle du §3)."""
    if a.get("verdict") != "OK":
        return "b"
    if b.get("verdict") != "OK":
        return "a"
    if comparaison is not None and comparaison.get("au_dela_du_bruit") and a["score"] > b["score"]:
        return "a"
    if comparaison is not None and comparaison.get("ecart_moyen", 0.0) >= 0 and a["score"] >= b["score"] \
            and a["gagnants_par_jour"] > b["gagnants_par_jour"] * 1.02:
        return "a"
    return "b"


def lire_table(chemin: str | Path) -> pd.DataFrame:
    chemin = Path(chemin)
    if chemin.suffix == ".parquet":
        return pd.read_parquet(chemin)
    return pd.read_csv(chemin)


def main() -> int:
    p = argparse.ArgumentParser(description="Score ScalpIA d'une liste d'ordres")
    p.add_argument("ordres", help="fichier .parquet ou .csv des ordres exécutés")
    p.add_argument("--jours", required=True, help="fichier .npy ou .json des journées de séance de la période testée")
    p.add_argument("--sortie", default=None)
    a = p.parse_args()
    tr = lire_table(a.ordres)
    jours = np.load(a.jours) if a.jours.endswith(".npy") else np.array(json.loads(Path(a.jours).read_text()))
    res = calculer(tr, jours)
    txt = json.dumps(res, indent=1, ensure_ascii=False, default=float)
    if a.sortie:
        Path(a.sortie).write_text(txt)
    print(txt)
    return 0 if res["verdict"] == "OK" else 2


if __name__ == "__main__":
    sys.exit(main())
