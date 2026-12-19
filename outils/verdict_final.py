"""JUGE — le verdict de l'épreuve finale (étape 10). Il vient du calcul, pas de moi.

Règle figée à l'étape 1, AVANT d'avoir vu la moindre donnée scellée. Le bot est VALIDÉ seulement si TOUTES
ces lignes sont vraies sur les données scellées, utilisées une seule fois :

  1. le gain prudent du jour (score : borne basse à 2,5 %, capital réinvesti) est positif ;
  2. le gain bat nettement des entrées au hasard : valeur p < 0,01 face aux DEUX témoins (jour et sens tirés ;
     jour seul tiré, sens gardé) et gain au-dessus de 95 % des témoins ;
  3. il résiste à la correction du nombre d'essais (Deflated Sharpe Ratio ≥ 0,95 avec TOUS les essais comptés) ;
  4. il survit à des frais plus mauvais que prévu (score encore positif avec le spread × 1,5) ;
  5. il ne repose pas sur quelques trades (gain encore positif sans les 1 % meilleurs trades) ;
  6. il ne repose pas sur quelques journées (gain encore positif sans les 5 % meilleures journées) ;
  7. il ne repose pas sur un réglage exact (les réglages voisins gardent l'essentiel du gain, outils/stabilite.py) ;
  8. aucune pratique interdite (§6) ;
  9. les données scellées ont servi une seule fois ;
 10. l'épreuve a été passée dans le testeur MT5 avec le .ex5 final, et ses trades concordent avec le moteur.

Ce juge ne lit AUCUN chiffre tout fait : il reçoit les pièces (listes d'ordres, décisions, marché, réglages voisins)
et relance lui-même les juges figés — score, témoins (graine figée), Deflated Sharpe avec le compteur automatique
des essais, stabilité des réglages voisins, registre du scellé, concordance MT5 / moteur. Une pièce absente ou
illisible rend la ligne fausse ; elle ne fait jamais planter le verdict et ne vaut jamais « vrai ».

La période jugée n'est pas choisie après coup : c'est celle annoncée à l'ouverture des données scellées
(outils/scelle.py ouvrir --periode), et elle commence à la première journée de la zone scellée.

Les tirages des deux témoins demandent le marché scellé : ils sont faits pendant l'unique ouverture et gardés dans
<dossier>/temoins.json. La porte de l'étape 10 relance ensuite ce juge sans le marché (--sans-marche) : tout est
recalculé à partir des listes d'ordres, et les tirages gardés sont relus tels quels.

Si seule la ligne 10 manque parce qu'elle demande une action que seul le propriétaire peut faire (se connecter
à MT5), le verdict est NON VALIDÉ, avec la mention « en attente du propriétaire ».

Dossier de l'épreuve (rapports/etape10/epreuve/) : un fichier epreuve.json
    {"symbole": "USTEC", "periode": ["2026-06-01", "2026-12-17"],
     "table": "ordres.parquet", "table_frais_durs": "ordres_frais_durs.parquet",
     "decisions": "decisions.npz"   (t_dec, sens, tp, sl, duree_max, fraction : les décisions du bot),
     "voisins": [{"parametre": "tp", "valeur": 10, "table": "voisin_tp_bas.parquet"}, ...],
     "config_champion": "config.json", "bornes": {}, "sans_voisin": null,
     "origine_trades": "testeur_mt5", "table_moteur": "ordres_moteur.parquet", "action_proprietaire": false}

    python outils/verdict_final.py rapports/etape10/epreuve --sortie rapports/etape10/verdict.json
    python outils/verdict_final.py rapports/etape10/epreuve --sans-marche --sortie /tmp/verdict_relu.json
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

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import scelle, score, stabilite, stats, temoin  # noqa: E402

SEUIL_TEMOIN = temoin.SEUIL_P
SEUIL_DSR = 0.95
FACTEUR_FRAIS_DURS = 1.5
PART_ORDRES_COMMUNS = 0.90
TOLERANCE_ENTREE_S = 2
PART_TRADES_CONCORDANTS = 0.99
ECART_RENDEMENT_MAX = 0.02
VALIDE, NON_VALIDE = "VALIDÉ", "NON VALIDÉ"


def _positif(x) -> bool:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return False
    return bool(math.isfinite(v) and v > 0)


def _apparier(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """Ordres de `a` retrouvés dans `b` : même sens, entrées à TOLERANCE_ENTREE_S secondes près ; chaque ordre de `b`
    ne sert qu'une fois. Renvoie les positions (_i dans a, _j dans b)."""
    ga = pd.DataFrame({"t": a["t_entree"].to_numpy(np.int64), "sens": a["sens"].to_numpy(np.int64),
                       "_i": np.arange(len(a))}).sort_values("t", kind="stable")
    gb = pd.DataFrame({"t": b["t_entree"].to_numpy(np.int64), "sens": b["sens"].to_numpy(np.int64),
                       "_j": np.arange(len(b))}).sort_values("t", kind="stable")
    m = pd.merge_asof(ga, gb, on="t", by="sens", direction="nearest", tolerance=TOLERANCE_ENTREE_S)
    m = m.dropna(subset=["_j"]).drop_duplicates(subset=["_j"])
    return m[["_i", "_j"]].astype(np.int64)


def frais_durs(table: pd.DataFrame, table_durs: pd.DataFrame, periode, score_normal: dict) -> dict:
    """Ligne 4 : la seconde table rejoue les MÊMES décisions avec un spread au moins 1,5 fois plus large."""
    fd = score.calculer(table_durs, periode)
    for t in (table, table_durs):
        if "cout_spread_frac" not in t.columns:
            return {"ok": False, "raison": "colonne cout_spread_frac absente : le spread payé ne peut pas être vérifié"}
    if fd.get("verdict") != "OK":
        return {"ok": False, "verdict": fd.get("verdict"), "score": fd.get("score"), "raisons": fd.get("raisons", [])}
    paires = _apparier(table, table_durs)
    part = len(paires) / max(1, len(table))
    ca = table["cout_spread_frac"].to_numpy(np.float64)[paires["_i"].to_numpy()]
    cb = table_durs["cout_spread_frac"].to_numpy(np.float64)[paires["_j"].to_numpy()]
    utiles = ca > 0
    rapport = float(np.median(cb[utiles] / ca[utiles])) if utiles.any() else float("nan")
    memes = part >= PART_ORDRES_COMMUNS and len(table_durs) <= len(table) / PART_ORDRES_COMMUNS
    plus_dur = math.isfinite(rapport) and rapport >= FACTEUR_FRAIS_DURS - 0.01
    pas_mieux = score_normal.get("score") is not None and fd["score"] <= score_normal["score"] + 1e-9
    return {"ok": bool(_positif(fd.get("score")) and memes and plus_dur and pas_mieux),
            "verdict": fd.get("verdict"), "score": fd.get("score"), "raisons": fd.get("raisons", []),
            "part_ordres_communs": part, "rapport_des_spreads_median": rapport, "memes_ordres": bool(memes),
            "spread_plus_large": bool(plus_dur), "score_pas_meilleur_qu_en_frais_normaux": bool(pas_mieux)}


def concordance(table_mt5: pd.DataFrame, table_moteur: pd.DataFrame) -> dict:
    """Ligne 10 : les trades du testeur MT5 et ceux du moteur du laboratoire, sur les mêmes données.

    IDENTIQUE si au moins 99 % des ordres se retrouvent des deux côtés (même sens, entrées à 2 secondes près)
    et si, sur ces ordres, la somme des écarts de rendement ne dépasse pas 2 % de la somme des rendements."""
    try:
        ra, rb = score._rendements_ordres(table_mt5), score._rendements_ordres(table_moteur)
        if not len(table_mt5) or not len(table_moteur):
            return {"statut": "DIFFERENT", "raison": "une des deux tables est vide", "n_mt5": len(table_mt5), "n_moteur": len(table_moteur)}
        paires = _apparier(table_mt5, table_moteur)
    except (KeyError, TypeError, ValueError) as e:
        return {"statut": "ILLISIBLE", "raison": str(e)}
    part = len(paires) / max(len(table_mt5), len(table_moteur))
    da, db = ra[paires["_i"].to_numpy()], rb[paires["_j"].to_numpy()]
    ecart = float(np.abs(da - db).sum() / max(1e-300, np.abs(da).sum())) if len(paires) else float("inf")
    ok = part >= PART_TRADES_CONCORDANTS and ecart <= ECART_RENDEMENT_MAX
    return {"statut": "IDENTIQUE" if ok else "DIFFERENT", "part_trades_communs": part, "ecart_relatif_des_rendements": ecart,
            "n_mt5": int(len(table_mt5)), "n_moteur": int(len(table_moteur))}


def _periode_annoncee(periode) -> tuple[bool, str]:
    """La période jugée est celle annoncée à l'ouverture du scellé, et elle part du début de la zone scellée."""
    reg = scelle.lire_registre()
    ouv = reg.get("ouvertures")
    if not isinstance(ouv, list) or len(ouv) != 1 or not isinstance(ouv[0], dict):
        return False, "aucune ouverture unique au registre"
    annoncee = ouv[0].get("periode")
    if not isinstance(annoncee, (list, tuple)) or len(annoncee) != 2:
        return False, "aucune période annoncée à l'ouverture"
    if not isinstance(periode, tuple) or list(periode) != [str(annoncee[0]), str(annoncee[1])]:
        return False, f"période jugée {periode} différente de la période annoncée {list(annoncee)}"
    if str(annoncee[0]) != scelle.date_debut("scelle").isoformat():
        return False, f"la période annoncée ne part pas du début de la zone scellée ({scelle.date_debut('scelle')})"
    return True, f"période annoncée à l'ouverture : {annoncee[0]} → {annoncee[1]}"


def _lire_temoin(d: dict) -> dict:
    """Tirages d'un témoin relus depuis temoins.json (listes → tableaux)."""
    return {"mode": d.get("mode"), "n_tirages": int(d.get("n_tirages") or 0), "fuseau": d.get("fuseau"),
            **{k: np.asarray(d.get(k) if d.get(k) is not None else [], dtype=np.float64)
               for k in ("scores", "croissances_pb", "win_rates", "gains_moyens_pb", "n_trades", "n_hors_fenetre")}}


def _ecrire_temoin(t: dict) -> dict:
    return {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in t.items()}


def calculer_verdict(p: dict, n_tirages_temoin: int = temoin.N_TIRAGES_MIN) -> dict:
    """p : les pièces de l'épreuve (objets chargés : tables pandas, décisions, marché). Tout est recalculé ici.

    Sans marché (p["marche"] absent), les tirages des témoins sont ceux gardés pendant l'ouverture (p["temoins"])."""
    lignes = []

    def ligne(numero: int, critere: str, ok, detail: str) -> None:
        lignes.append({"numero": numero, "critere": critere, "ok": bool(ok is True or ok is np.True_), "detail": " ".join(str(detail).split())})

    def essayer(f, defaut: dict) -> dict:
        try:
            return f()
        except Exception as e:                       # une pièce absente ou illisible rend la ligne fausse
            return {**defaut, "erreur": f"{type(e).__name__} : {e}"}

    periode = p.get("periode")
    if isinstance(periode, (list, tuple)) and len(periode) == 2 and all(isinstance(x, str) for x in periode):
        periode = tuple(periode)
    table = p.get("table")
    # --- le score, recalculé par le juge figé, sur la période annoncée à l'ouverture du scellé
    sc = essayer(lambda: score.calculer(table, periode, detail=True), {"verdict": "ILLISIBLE", "raisons": ["table ou période illisible"]})
    ok_juge = sc.get("verdict") == "OK"
    dans = essayer(lambda: {"ok": bool(ok_juge and int(np.min(sc["_jours"])) >= scelle.jours_decoupage()["scelle"][0])}, {"ok": False})
    ann = essayer(lambda: dict(zip(("ok", "detail"), _periode_annoncee(periode))), {"ok": False, "detail": "registre illisible"})
    ligne(1, "Gain prudent du jour positif", ok_juge and dans["ok"] and ann["ok"] and _positif(sc.get("score")),
          f"score = {sc.get('score')} pb du capital par jour (croissance moyenne {sc.get('croissance_jour_pb')}) ; "
          f"journées {sc.get('premier_jour')} → {sc.get('dernier_jour')} "
          + ("dans la zone scellée" if dans["ok"] else "HORS de la zone scellée ou illisibles") + f" ; {ann.get('detail')} ; "
          + "; ".join(sc.get("raisons", []) or []) + " " + str(sc.get("erreur", "")))

    # --- les deux témoins : tirés avec la graine figée (marché présent) ou relus (tirages gardés pendant l'ouverture)
    tirages: dict = {}

    def temoins() -> dict:
        if p.get("marche") is not None:
            m = p["marche"]
            jours_marche = p.get("jours_marche")
            if jours_marche is None:
                from labo import marche as _marche
                jours_marche = _marche.journees(m)
            commun = dict(fraction=p["fraction"], parametres_moteur=p["parametres_moteur"], periode=periode,
                          n_tirages=max(int(n_tirages_temoin), temoin.N_TIRAGES_MIN), table=table)
            tirages["jour_et_sens"] = temoin.tirer(m, p["ordres"], jours_marche, mode="jour_et_sens", graine=stats.GRAINE, **commun)
            tirages["jour_seul"] = temoin.tirer(m, p["ordres"], jours_marche, mode="jour_seul", graine=stats.GRAINE + 1, **commun)
            origine = "tirés maintenant"
        else:
            tirages["jour_et_sens"] = _lire_temoin(p["temoins"]["jour_et_sens"])
            tirages["jour_seul"] = _lire_temoin(p["temoins"]["jour_seul"])
            origine = "relus (tirés pendant l'ouverture du scellé)"
        return {**temoin.juger(sc, tirages["jour_et_sens"], tirages["jour_seul"]), "origine_des_tirages": origine}

    t = essayer(temoins, {"bat_le_hasard": False}) if ok_juge else {"bat_le_hasard": False, "raison": "score refusé"}
    ligne(2, "Bat nettement des entrées au hasard", t.get("bat_le_hasard") is True,
          f"valeur p = {t.get('p_valeur')} ; bot {t.get('gain_strategie_pb')} pb/j, 95e centile des témoins "
          f"{t.get('gain_temoin_q95_pb')} ({t.get('n_tirages')} tirages par témoin, {t.get('origine_des_tirages')}) "
          f"{t.get('raison', '')} {t.get('erreur', '')}")

    # --- correction du nombre d'essais : compteur automatique
    def dsr() -> dict:
        from outils import boucle
        c = boucle.compte_essais()
        return {**stats.sharpe_deflate(sc["_croissances"], c["n_essais"], c.get("variance_sharpes"), c.get("jours_des_essais")), "compte": c}

    d = essayer(dsr, {"dsr": float("nan")}) if ok_juge else {"dsr": float("nan")}
    v_dsr = d.get("dsr")
    n_comptes = int((d.get("compte") or {}).get("n_essais") or 0)     # un journal des essais vide ne vaut jamais « vrai »
    ligne(3, "Résiste à la correction du nombre d'essais",
          isinstance(v_dsr, float) and math.isfinite(v_dsr) and v_dsr >= SEUIL_DSR and n_comptes >= 1,
          f"Deflated Sharpe Ratio = {v_dsr} avec {n_comptes} essais comptés automatiquement "
          f"(Sharpe {d.get('sharpe')}, meilleur essai sans avantage {d.get('sharpe_hasard')}) {d.get('erreur', '')}")
    # --- frais durs
    fd = essayer(lambda: frais_durs(table, p["table_frais_durs"], periode, sc), {"ok": False}) if ok_juge else {"ok": False}
    ligne(4, "Survit à des frais plus mauvais que prévu", fd.get("ok") is True,
          f"score avec spread × {FACTEUR_FRAIS_DURS:g} = {fd.get('score')} pb/j ; mêmes ordres : {fd.get('memes_ordres')} "
          f"({fd.get('part_ordres_communs')}) ; rapport des spreads : {fd.get('rapport_des_spreads_median')} "
          f"{fd.get('raison', '')} {fd.get('erreur', '')}")
    ligne(5, "Ne repose pas sur quelques trades", ok_juge and _positif(sc.get("gain_jour_sans_1pct_meilleurs_trades_pb")),
          f"gain sans les 1 % meilleurs trades = {sc.get('gain_jour_sans_1pct_meilleurs_trades_pb')} pb/j")
    ligne(6, "Ne repose pas sur quelques journées", ok_juge and _positif(sc.get("gain_jour_sans_5pct_meilleurs_jours_pb")),
          f"gain sans les 5 % meilleures journées = {sc.get('gain_jour_sans_5pct_meilleurs_jours_pb')} pb/j")

    # --- réglages voisins : chaque voisin est une liste d'ordres, notée par le juge du score
    def voisins() -> dict:
        reglages = p.get("reglages")
        if reglages is None and isinstance(p.get("config_champion"), dict):
            reglages, _ = stabilite.reglages_chiffres(p["config_champion"])
        lus = []
        for x in p.get("voisins") or []:
            sv = score.calculer(x["table"], periode, detail=True)
            lus.append({"parametre": x.get("parametre"), "valeur": x.get("valeur"),
                        "gains": sv["_gains"] if sv.get("verdict") == "OK" else None})
        return stabilite.reglages_voisins(sc["_gains"], lus, reglages, p.get("bornes"), p.get("sans_voisin"))

    v = essayer(voisins, {"ok": False}) if ok_juge else {"ok": False}
    ligne(7, "Ne repose pas sur un réglage exact", v.get("ok") is True and (int(v.get("n_voisins") or 0) >= 2 or v.get("reglages") == {}),
          f"{v.get('part_reglages_qui_tiennent')} des {v.get('n_reglages')} réglages tiennent ({v.get('n_voisins')} voisins) ; "
          f"incomplets : {v.get('reglages_sans_les_deux_cotes')} ; perdants : {v.get('voisins_perdants')} ; "
          f"invalides : {v.get('voisins_invalides')} {v.get('raison', '')} {v.get('erreur', '')}")
    ligne(8, "Aucune pratique interdite", ok_juge and sc.get("controle_interdits") is True,
          "juge du score : " + str(sc.get("verdict")) + " (contrôle des interdits : " + str(sc.get("controle_interdits")) + ") "
          + "; ".join(sc.get("raisons", []) or []))
    # --- registre du scellé, lu directement
    reg = essayer(scelle.lire_registre, {})
    ouvertures = reg.get("ouvertures")
    n_ouv = len(ouvertures) if isinstance(ouvertures, list) else -1
    ligne(9, "Données scellées utilisées une seule fois", n_ouv == 1 and reg.get("etat") in ("OUVERT", "UTILISE"),
          f"ouvertures : {n_ouv} ; état : {reg.get('etat')}")
    # --- testeur MT5 et concordance avec le moteur
    c = essayer(lambda: concordance(table, p["table_moteur"]), {"statut": "NON_VERIFIE"}) if p.get("table_moteur") is not None \
        else {"statut": "NON_VERIFIE", "raison": "liste d'ordres du moteur absente"}
    mt5 = p.get("origine_trades") == "testeur_mt5" and c.get("statut") == "IDENTIQUE"
    ligne(10, "Épreuve passée dans le testeur MT5 avec le .ex5 final", mt5,
          f"origine des trades : {p.get('origine_trades')} ; concordance : {c.get('statut')} "
          f"(trades communs {c.get('part_trades_communs')}, écart {c.get('ecart_relatif_des_rendements')}) {c.get('raison', '')} {c.get('erreur', '')}")
    manquantes = [x["numero"] for x in lignes if not x["ok"]]
    valide = not manquantes
    attente = (manquantes == [10]) and p.get("action_proprietaire") is True
    resume_score = {k: sc.get(k) for k in ("verdict", "score", "croissance_jour_pb", "gain_jour_moyen_pb", "n_jours", "n_trades",
                                           "trades_par_jour", "gagnants_par_jour", "win_rate", "part_journees_gagnantes",
                                           "perte_max", "premier_jour", "dernier_jour", "empreinte_table")}
    return {"juge": "outils/verdict_final.py", "verdict": VALIDE if valide else NON_VALIDE, "lignes": lignes,
            "lignes_manquantes": manquantes, "en_attente_du_proprietaire": bool(attente),
            "seuils": {"temoin_p": SEUIL_TEMOIN, "dsr": SEUIL_DSR, "frais_durs": FACTEUR_FRAIS_DURS},
            "score": resume_score, "temoins": {k: x for k, x in t.items() if k not in ("jour_et_sens", "jour_seul")},
            "dsr": {k: x for k, x in d.items() if k != "compte"}, "essais": d.get("compte"), "frais_durs": fd,
            "voisins": {k: x for k, x in v.items() if k != "voisins"}, "concordance_mt5": c, "_tirages": tirages}


# ------------------------------------------------------------------ dossier de l'épreuve
def _sha(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def fichiers_pieces(dossier: Path) -> list[str]:
    """Noms des fichiers du dossier désignés par epreuve.json (tables, décisions, voisins, configuration)."""
    e = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8"))
    noms = ["epreuve.json"] + [e[k] for k in ("table", "table_frais_durs", "table_moteur", "decisions", "config_champion") if e.get(k)]
    noms += [x["table"] for x in e.get("voisins") or [] if x.get("table")]
    return noms


def charger_pieces(dossier: Path, avec_marche: bool = True) -> dict:
    """Charge les pièces décrites par <dossier>/epreuve.json.

    avec_marche : lit le marché par le gardien (zone scellée OUVERTE exigée) pour tirer les témoins ; sinon les
    tirages gardés dans <dossier>/temoins.json sont relus."""
    e = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8"))
    p: dict = {k: e.get(k) for k in ("symbole", "periode", "bornes", "sans_voisin", "origine_trades", "action_proprietaire")}

    def table(cle: str):
        return score.lire_table(dossier / e[cle]) if e.get(cle) and (dossier / e[cle]).exists() else None

    p["table"], p["table_frais_durs"], p["table_moteur"] = table("table"), table("table_frais_durs"), table("table_moteur")
    if e.get("decisions") and (dossier / e["decisions"]).exists():
        z = np.load(dossier / e["decisions"])
        p["ordres"] = {k: z[k] for k in ("t_dec", "sens", "tp", "sl", "duree_max") if k in z.files}
        p["fraction"] = z["fraction"] if "fraction" in z.files else None
    p["voisins"] = [{"parametre": x.get("parametre"), "valeur": x.get("valeur"), "table": score.lire_table(dossier / x["table"])}
                    for x in e.get("voisins") or [] if x.get("table") and (dossier / x["table"]).exists()]
    if e.get("config_champion") and (dossier / e["config_champion"]).exists():
        p["config_champion"] = json.loads((dossier / e["config_champion"]).read_text(encoding="utf-8"))
    if avec_marche:
        from labo import marche
        p["marche"] = marche.charger(e["symbole"], e["periode"][0], e["periode"][1], scenario="base", motif="épreuve finale (étape 10)")
        p["parametres_moteur"] = marche.parametres_moteur()
    elif (dossier / "temoins.json").exists():
        p["temoins"] = json.loads((dossier / "temoins.json").read_text(encoding="utf-8"))
    return p


def juger_dossier(dossier: Path, avec_marche: bool = True) -> dict:
    """Verdict d'un dossier d'épreuve. Avec le marché, les tirages des témoins sont écrits dans temoins.json."""
    from outils import empreintes
    res = calculer_verdict(charger_pieces(dossier, avec_marche))
    tirages = res.pop("_tirages")
    if avec_marche and set(tirages) == {"jour_et_sens", "jour_seul"}:
        (dossier / "temoins.json").write_text(json.dumps({k: _ecrire_temoin(x) for k, x in tirages.items()}, default=float), encoding="utf-8")
    res["pieces"] = {nom: (_sha(dossier / nom) if (dossier / nom).exists() else None)
                     for nom in fichiers_pieces(dossier) + ["temoins.json"]}
    res["empreinte_juges"] = empreintes.empreinte_globale()
    return res


def relire(dossier: Path, verdict_enregistre: dict) -> dict:
    """Pour la porte de l'étape 10 : relance le juge sans le marché et compare au verdict enregistré."""
    ecarts = []
    try:
        recalc = juger_dossier(dossier, avec_marche=False)
    except Exception as e:
        return {"ok": False, "ecarts": [f"dossier illisible : {type(e).__name__} : {e}"], "verdict": None}
    if verdict_enregistre.get("verdict") != recalc["verdict"]:
        ecarts.append(f"verdict enregistré {verdict_enregistre.get('verdict')!r}, recalculé {recalc['verdict']!r}")
    avant = {x.get("numero"): x.get("ok") for x in verdict_enregistre.get("lignes") or [] if isinstance(x, dict)}
    for x in recalc["lignes"]:
        if avant.get(x["numero"]) is not x["ok"]:
            ecarts.append(f"ligne {x['numero']} : enregistrée {avant.get(x['numero'])}, recalculée {x['ok']}")
    for nom, h in (verdict_enregistre.get("pieces") or {}).items():
        if recalc["pieces"].get(nom) != h:
            ecarts.append(f"pièce modifiée depuis le verdict : {nom}")
    if set(recalc["pieces"]) - set(verdict_enregistre.get("pieces") or {}):
        ecarts.append("pièces absentes du verdict enregistré")
    return {"ok": not ecarts, "ecarts": ecarts, "verdict": recalc["verdict"], "en_attente_du_proprietaire": recalc["en_attente_du_proprietaire"]}


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("dossier", help="dossier des pièces de l'épreuve (contient epreuve.json)")
    a.add_argument("--sortie", default=None)
    a.add_argument("--sans-marche", action="store_true", help="relit les tirages des témoins gardés pendant l'ouverture")
    x = a.parse_args()
    res = juger_dossier(Path(x.dossier), avec_marche=not x.sans_marche)
    if x.sortie:
        Path(x.sortie).parent.mkdir(parents=True, exist_ok=True)
        Path(x.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    for l in res["lignes"]:
        print(("[OUI] " if l["ok"] else "[NON] ") + f"{l['numero']:>2}. {l['critere']} — {l['detail']}")
    print("VERDICT :", res["verdict"] + (" (en attente du propriétaire)" if res["en_attente_du_proprietaire"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
