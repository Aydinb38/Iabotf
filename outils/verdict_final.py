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
  7. il ne repose pas sur un réglage exact (les réglages voisins gardent l'essentiel du gain, outils/stabilite.py ; les réglages sont
     lus dans la configuration du champion de l'étape 8, et chaque voisin est refabriqué par son générateur) ;
  8. aucune pratique interdite (§6) ;
  9. les données scellées ont servi une seule fois ;
 10. l'épreuve a été passée dans le testeur MT5 avec le .ex5 final, et ses trades concordent avec le moteur.

Ce juge ne lit AUCUN chiffre tout fait : il reçoit les pièces (listes d'ordres, décisions, marché, réglages voisins)
et relance lui-même les juges figés — score, témoins (graine figée), Deflated Sharpe avec le compteur automatique
des essais, stabilité des réglages voisins, registre du scellé, concordance MT5 / moteur. Une pièce absente ou
illisible rend la ligne fausse ; elle ne fait jamais planter le verdict et ne vaut jamais « vrai ».

Le bot jugé est celui de l'étape 8 : même indice, même configuration (à l'octet près), mêmes réglages voisins, mêmes limites déclarées
que rapports/etape8/champion.json. Pendant l'ouverture, son générateur est relancé avec cette configuration, puis avec celle de
chaque voisin (outils/porte.py, `lier_les_reglages`) : toutes les listes doivent en sortir, sinon rien n'est calculé ni inscrit.

La période jugée n'est pas choisie après coup : c'est celle annoncée à l'ouverture des données scellées
(outils/scelle.py ouvrir --periode), et elle commence à la première journée de la zone scellée.

Les tirages des deux témoins demandent le marché scellé : ils sont faits pendant l'unique ouverture, après avoir prouvé que
les décisions données donnent bien la liste d'ordres du moteur (mêmes prix, mêmes stops, mêmes objectifs), et gardés dans
<dossier>/temoins.json. La porte de l'étape 10 relance ensuite ce juge sans le marché (--sans-marche) : tout est
recalculé à partir des listes d'ordres, et les tirages gardés sont relus tels quels. Une relecture ne s'inscrit pas ; si elle ne redonne
pas le verdict et les lignes fausses inscrits, elle est refusée sans rien montrer.

La liste aux frais durs est refaite pendant l'ouverture par ce juge : il rejoue les décisions avec le spread × 1,5
(`liste_aux_frais_durs`) et note SA liste ; celle du dossier doit lui être égale, sinon rien n'est inscrit.

UN SEUL VERDICT. Le verdict tiré du marché est inscrit au registre du scellé AVANT d'être écrit ou affiché, avec l'empreinte de TOUTES
les pièces et les numéros des lignes fausses : le premier calcul est le seul. Une pièce refaite ensuite, même autour de la même liste
d'ordres, est refusée sans rien montrer, et la tentative est comptée. La relecture sans le marché (--sans-marche) ne montre rien
avant cette inscription, ni pour d'autres pièces que celles inscrites. Comme cette inscription est définitive, un
dossier incomplet est refusé avant tout calcul (aucun chiffre n'est montré) ; il se corrige puis se représente. Un passage plus tard
dans le testeur MT5 par le propriétaire n'est jamais un nouveau verdict : il se lit avec outils/analyser_demo.py.
Ensuite : `python outils/scelle.py refermer --dossier <dossier>`, puis enregistrer dans git le registre, le dossier de l'épreuve et le verdict.

Si seule la ligne 10 manque parce qu'elle demande une action que seul le propriétaire peut faire (se connecter
à MT5), le verdict est NON VALIDÉ, avec la mention « en attente du propriétaire ».

Dossier de l'épreuve (rapports/etape10/epreuve/) : un fichier epreuve.json
    {"symbole": "USTEC", "periode": ["2026-06-01", "2026-12-17"],
     "table": "ordres.parquet", "table_frais_durs": "ordres_frais_durs.parquet",
     "decisions": "decisions.npz"   (t_dec, sens, tp, sl, duree_max, fraction : les décisions du bot),
     "voisins": [{"parametre": "tp", "valeur": 10, "table": "voisin_tp_bas.parquet"}, ...],
     "config_champion": "config.json", "bornes": {}, "sans_voisin": null,
     "origine_trades": "testeur_mt5"        (ou "moteur" si le testeur demande une action du propriétaire),
     "rapport_mt5": "rapport.htm", "sha256_rapport_mt5": "...", "sha256_ex5": "...",
     "table_moteur": "ordres_moteur.parquet", "action_proprietaire": false}
La liste du testeur vient de l'export du bot : colonnes d'outils/score.py, plus `cout_spread_frac`, `tp`, `silence` (calculée sur les
cotations du testeur, même règle que labo/marche.traverse_silence) et `motif`.
Le rapport du testeur (.htm) est relu : nombre de trades, et chaque entrée de son tableau « Deals » (sens, prix, minute et seconde) comparée
à la liste. Code retour : 0 seulement pour « VALIDÉ ».

    python outils/verdict_final.py rapports/etape10/epreuve --sortie rapports/etape10/verdict.json
    python outils/verdict_final.py rapports/etape10/epreuve --sans-marche --sortie /tmp/verdict_relu.json
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import html
import json
import math
import re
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
# Part de la surcharge de spread annoncée qui doit se retrouver dans les prix d'entrée quand les mêmes décisions paient un spread × 1,5.
# Le moteur entre au demi-spread : la part vaut 0,5 sur tous les ordres, quels que soient l'indice et les réglages (mesuré sur trois
# marchés, rapports/etape1/corrections/portes.md). Une colonne multipliée sans toucher aux prix donne 0.
ENTREE_PAYEE_MIN = 0.45
# La règle se vérifie ordre par ordre : au plus 2 % des ordres peuvent s'en écarter (0 % mesuré, même rapport).
PART_ORDRES_PAYES = 0.98
TOLERANCE_SORTIE = 0.05                          # à l'objectif, en part de la surcharge (mesuré : 0,000 du 1er au 90e centile)
PAYE_EN_TOUT_MIN = 0.70                          # au temps, entrée et sortie (mesuré sur trois indices réels : 0,73 au 1er centile, 1,00 au milieu)
TOLERANCE_PRIX_RAPPORT = 1e-6                    # prix du rapport du testeur, écrits avec les décimales de l'indice
VALIDE, NON_VALIDE = "VALIDÉ", "NON VALIDÉ"
# Le marché se charge avec les jours d'avant (l'élan : horaires habituels, moyennes) : ceux de mai 2026 sont dans la zone de contrôle.
REGARD = (10, "épreuve finale : jours d'avant le 1er juin, pour amorcer le marché")
TIRES, RELUS = "tirés maintenant", "relus (tirés pendant l'ouverture du scellé)"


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


def frais_durs(table: pd.DataFrame, table_durs: pd.DataFrame, periode, score_normal: dict, levier_max: float = score.LEVIER_MAX) -> dict:
    """Ligne 4 : la seconde table rejoue les MÊMES décisions avec un spread au moins 1,5 fois plus large, vraiment payé dans les prix."""
    fd = score.calculer(table_durs, periode, levier_max=levier_max, spread_x=FACTEUR_FRAIS_DURS)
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
    par_ordre = _paiement_par_ordre(table.iloc[paires["_i"].to_numpy()], table_durs.iloc[paires["_j"].to_numpy()])
    plus_dur = math.isfinite(rapport) and rapport >= FACTEUR_FRAIS_DURS - 0.01 and par_ordre["part_au_bon_spread"] >= PART_ORDRES_PAYES
    pas_mieux = score_normal.get("score") is not None and fd["score"] <= score_normal["score"] + 1e-9
    payee = par_ordre["part_payee"] >= PART_ORDRES_PAYES and par_ordre["part_non_rendue"] >= PART_ORDRES_PAYES and par_ordre["stops_pas_rendus"]
    return {"ok": bool(_positif(fd.get("score")) and memes and plus_dur and pas_mieux and payee), **par_ordre, "surcharge_payee_dans_les_prix": bool(payee),
            "verdict": fd.get("verdict"), "score": fd.get("score"), "raisons": fd.get("raisons", []),
            "part_ordres_communs": part, "rapport_des_spreads_median": rapport, "memes_ordres": bool(memes),
            "spread_plus_large": bool(plus_dur), "score_pas_meilleur_qu_en_frais_normaux": bool(pas_mieux)}


def _paiement_par_ordre(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    """Ordre par ordre, `b` (spread × 1,5) a-t-il payé plus que `a` ? Parts des ordres : au bon spread ; surcharge payée à l'entrée ;
    surcharge pas rendue à la sortie. Un ordre fermé au même instant pour le même motif paie l'autre moitié s'il ferme au temps ; à
    l'objectif, placé à partir du prix d'entrée, sa sortie monte de ce que l'entrée a monté, jamais plus. Un stop part au premier prix
    qui le touche : seule la moyenne de ces ordres dit quelque chose (elle ne doit pas être négative, à trois erreurs types près)."""
    def col(t, nom):
        return t[nom].to_numpy(np.float64)

    ca, cb, sens = col(a, "cout_spread_frac"), col(b, "cout_spread_frac"), col(a, "sens")
    entree, extra = col(a, "prix_entree"), cb - ca
    with np.errstate(divide="ignore", invalid="ignore"):
        a_l_entree = sens * (col(b, "prix_entree") - entree) / entree / extra
        en_tout = a_l_entree - sens * (col(b, "prix_sortie") - col(a, "prix_sortie")) / entree / extra
        payes = (extra > 0) & (a_l_entree >= ENTREE_PAYEE_MIN)
        bons = (ca > 0) & (cb / ca >= FACTEUR_FRAIS_DURS - 0.01)
    motif = [t["motif"].astype(str).to_numpy() if "motif" in t.columns else np.full(len(t), "") for t in (a, b)]
    meme_sortie = (np.abs(col(a, "t_sortie") - col(b, "t_sortie")) <= TOLERANCE_ENTREE_S) & (motif[0] == motif[1])
    au_stop, au_temps = np.isin(motif[0], ("stop", "stop_gap")), np.isin(motif[0], ("temps", "fin_seance", "ferme_aussitot"))
    rendus = meme_sortie & ~au_stop & ~(en_tout >= np.where(au_temps, PAYE_EN_TOUT_MIN, -TOLERANCE_SORTIE))
    stops = en_tout[meme_sortie & au_stop]
    ecart = 3 * float(stops.std(ddof=1)) / math.sqrt(len(stops)) if len(stops) > 1 else float("inf")
    taille = np.abs(col(a, "fraction"))
    surcharge = float((extra * taille).sum())
    baisse = float((score._rendements_ordres(a) - score._rendements_ordres(b)).sum())
    n = max(1, len(a))
    return {"part_au_bon_spread": float(bons.sum()) / n, "part_payee": float(payes.sum()) / n, "part_non_rendue": 1.0 - float(rendus.sum()) / n,
            "stops_pas_rendus": bool(len(stops) == 0 or stops.mean() + ecart >= 0), "moyenne_payee_aux_stops": float(stops.mean()) if len(stops) else None,
            "part_payee_a_l_entree": float(np.nanmedian(a_l_entree)) if len(a) and np.isfinite(a_l_entree).any() else 0.0,
            "baisse_sur_surcharge": baisse / surcharge if surcharge > 0 else None}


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


def _decisions_liees(p: dict, periode, table) -> str | None:
    """Refus en clair si les décisions ne donnent pas la liste d'ordres du moteur (prix, stops, objectifs) sur le marché de l'épreuve."""
    moteur_ = p.get("table_moteur") if p.get("origine_trades") == "testeur_mt5" else table
    if moteur_ is None:
        return "liste d'ordres du moteur absente : rien ne relie les décisions à la liste jugée"
    fraction = np.broadcast_to(np.asarray(p["fraction"], dtype=np.float64), np.shape(p["ordres"]["t_dec"]))
    refus, _ = temoin.lier(p["symbole"], [periode], {"moteur": (p["ordres"], fraction, moteur_)}, motif="épreuve finale (étape 10)",
                            regard_controle=REGARD)
    return refus["moteur"]


def _texte_du_rapport(octets: bytes) -> str:
    return octets.decode("utf-16" if octets[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", errors="replace")


def _nombre_de_trades_du_rapport(texte: str) -> int | None:
    """« Total Trades » d'un rapport du testeur (.htm) ; None s'il n'y est pas."""
    m = re.search(r"Total Trades:\s*([\d ]+)", re.sub(r"<[^>]+>", " ", texte))
    return int(m.group(1).replace(" ", "")) if m and m.group(1).strip() else None


def _entrees_du_rapport(texte: str) -> pd.DataFrame:
    """Les entrées du tableau « Deals » du rapport : seconde du serveur, sens, prix. Les colonnes sont trouvées par leur nom."""
    lignes = [[re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", x, flags=re.S | re.I)]
              for x in re.findall(r"<tr[^>]*>(.*?)</tr>", texte, flags=re.S | re.I)]
    debut = next((i for i, x in enumerate(lignes) if [c for c in x if c] == ["Deals"]), None)
    noms = lignes[debut + 1] if debut is not None and debut + 1 < len(lignes) else []
    if not {"Time", "Type", "Direction", "Price"} <= set(noms):
        raise ValueError("tableau « Deals » absent")
    deals = [dict(zip(noms, x)) for x in lignes[debut + 2:] if len(x) == len(noms)]
    entrees = [x for x in deals if x["Direction"].lower() == "in"]
    secondes = [_dt.datetime.strptime(x["Time"][:19], "%Y.%m.%d %H:%M:%S").replace(tzinfo=_dt.timezone.utc).timestamp() for x in entrees]
    return pd.DataFrame({"t": np.array(secondes, dtype=np.int64), "sens": [{"buy": 1, "sell": -1}[x["Type"].lower()] for x in entrees],
                         "prix": [float(x["Price"].replace(" ", "")) for x in entrees]})


def defauts_du_rapport(octets: bytes, table: pd.DataFrame) -> str | None:
    """Ce qui empêche le rapport du testeur MT5 d'être celui de cette liste d'ordres : nombre de trades, puis chaque entrée (sens, prix,
    minute et seconde ; l'heure n'est pas comparée, car le rapport est à l'heure du serveur). None s'ils vont ensemble."""
    texte = _texte_du_rapport(octets)
    n = _nombre_de_trades_du_rapport(texte)
    if "Strategy Tester" not in texte or n != len(table):
        return f"le rapport n'est pas celui de cette liste ({n} trades au rapport, {len(table)} dans la liste)"
    try:
        e = _entrees_du_rapport(texte).sort_values("t", kind="stable")
    except (ValueError, KeyError) as x:
        return f"le rapport ne contient pas ses trades : {x}"
    if len(e) != n:
        return f"le rapport annonce {n} trades, son tableau « Deals » a {len(e)} entrées"
    o = table.sort_values("t_entree", kind="stable")
    prix = o["prix_entree"].to_numpy(np.float64)
    ecart = np.abs((e["t"].to_numpy() - o["t_entree"].to_numpy(np.int64) + 1800) % 3600 - 1800)
    faux = (e["sens"].to_numpy() != o["sens"].to_numpy()) | (np.abs(e["prix"].to_numpy() - prix) > TOLERANCE_PRIX_RAPPORT * prix) | (ecart > TOLERANCE_ENTREE_S)
    return f"{int(faux.sum())} entrées du rapport ne sont pas celles de la liste" if faux.any() else None


def rapport_mt5(p: dict, table, empreinte_bot) -> tuple[bool, str]:
    """La liste vient-elle du testeur MT5, avec le .ex5 figé ? Rapport du testeur gardé avec son empreinte, colonne « silence » écrite."""
    octets = p.get("rapport_mt5")
    if not isinstance(octets, bytes) or not octets.strip():
        return False, "rapport du testeur MT5 absent"
    if hashlib.sha256(octets).hexdigest() != p.get("sha256_rapport_mt5"):
        return False, "sha256_rapport_mt5 absent, ou différent du rapport"
    if not empreinte_bot or p.get("sha256_ex5") != empreinte_bot:
        return False, "sha256_ex5 : pas le .ex5 figé à l'ouverture"
    if not re.search(r"(?<!\w)ScalpIA(?!\w)", _texte_du_rapport(octets)):
        return False, "le rapport ne cite pas ScalpIA"
    faux = defauts_du_rapport(octets, table)
    if faux:
        return False, faux
    if "silence" not in table.columns:
        return False, "colonne « silence » absente de la liste du testeur"
    return True, f"rapport du testeur : {len(table)} trades, chaque entrée retrouvée"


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
    levier = essayer(lambda: {"max": score.levier_du_compte(p["symbole"])}, {"max": 0.0})      # indice inconnu : aucun levier permis
    levier_max = levier["max"]
    # --- le score, recalculé par le juge figé, sur la période annoncée à l'ouverture du scellé
    sc = essayer(lambda: score.calculer(table, periode, detail=True, levier_max=levier_max), {"verdict": "ILLISIBLE", "raisons": ["table ou période illisible"]})
    ok_juge = sc.get("verdict") == "OK"
    dans = essayer(lambda: {"ok": bool(ok_juge and int(np.min(sc["_jours"])) >= scelle.jours_decoupage()["scelle"][0])}, {"ok": False})
    ann = essayer(lambda: dict(zip(("ok", "detail"), _periode_annoncee(periode))), {"ok": False, "detail": "registre illisible"})
    ligne(1, "Gain prudent du jour positif", ok_juge and dans["ok"] and ann["ok"] and _positif(sc.get("score")),
          f"score = {sc.get('score')} pb du capital par jour (croissance moyenne {sc.get('croissance_jour_pb')}) ; "
          f"journées {sc.get('premier_jour')} → {sc.get('dernier_jour')} "
          + ("dans la zone scellée" if dans["ok"] else "HORS de la zone scellée ou illisibles") + f" ; {ann.get('detail')} ; "
          + f"levier permis sur cet indice : {levier_max:g} ; " + "; ".join(sc.get("raisons", []) or []) + " " + str(sc.get("erreur", "")) + " " + str(levier.get("erreur", "")))

    # --- les deux témoins : tirés avec la graine figée (marché présent) ou relus (tirages gardés pendant l'ouverture)
    tirages: dict = {}

    def temoins() -> dict:
        if p.get("marche") is not None:
            m = p["marche"]
            refus = _decisions_liees(p, periode, table)
            if refus:
                raise ValueError(refus)
            jours_marche = p.get("jours_marche")
            if jours_marche is None:
                from labo import marche as _marche
                jours_marche = _marche.journees(m)
            commun = dict(fraction=p["fraction"], parametres_moteur=p["parametres_moteur"], periode=periode,
                          n_tirages=max(int(n_tirages_temoin), temoin.N_TIRAGES_MIN),
                          table=p.get("table_moteur") if p.get("origine_trades") == "testeur_mt5" else table)
            tirages["jour_et_sens"] = temoin.tirer(m, p["ordres"], jours_marche, mode="jour_et_sens", graine=stats.GRAINE, **commun)
            tirages["jour_seul"] = temoin.tirer(m, p["ordres"], jours_marche, mode="jour_seul", graine=stats.GRAINE + 1, **commun)
            origine = TIRES
        else:
            tirages["jour_et_sens"] = _lire_temoin(p["temoins"]["jour_et_sens"])
            tirages["jour_seul"] = _lire_temoin(p["temoins"]["jour_seul"])
            origine = RELUS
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
    fd = essayer(lambda: frais_durs(table, p["table_frais_durs"], periode, sc, levier_max), {"ok": False}) if ok_juge else {"ok": False}
    ligne(4, "Survit à des frais plus mauvais que prévu", fd.get("ok") is True,
          f"score avec spread × {FACTEUR_FRAIS_DURS:g} = {fd.get('score')} pb/j ; mêmes ordres : {fd.get('memes_ordres')} "
          f"({fd.get('part_ordres_communs')}) ; rapport des spreads : {fd.get('rapport_des_spreads_median')} ; "
          f"part de la surcharge payée à l'entrée : {fd.get('part_payee_a_l_entree')} (minimum {ENTREE_PAYEE_MIN}, vrai pour {fd.get('part_payee')} des ordres ; "
          f"pas rendue à la sortie : {fd.get('part_non_rendue')}, aux stops : {fd.get('stops_pas_rendus')} ; au bon spread : {fd.get('part_au_bon_spread')} ; minimum {PART_ORDRES_PAYES}) ; baisse totale / surcharge : {fd.get('baisse_sur_surcharge')} "
          f"{fd.get('raison', '')} {fd.get('erreur', '')}")
    ligne(5, "Ne repose pas sur quelques trades", ok_juge and _positif(sc.get("gain_jour_sans_1pct_meilleurs_trades_pb")),
          f"gain sans les 1 % meilleurs trades = {sc.get('gain_jour_sans_1pct_meilleurs_trades_pb')} pb/j")
    ligne(6, "Ne repose pas sur quelques journées", ok_juge and _positif(sc.get("gain_jour_sans_5pct_meilleurs_jours_pb")),
          f"gain sans les 5 % meilleures journées = {sc.get('gain_jour_sans_5pct_meilleurs_jours_pb')} pb/j")

    # --- réglages voisins : chaque voisin est une liste d'ordres, notée par le juge du score
    def voisins() -> dict:
        reglages, ecartes, textes = None, [], {}                      # lus dans la configuration, jamais dans une liste donnée à part
        if isinstance(p.get("config_champion"), dict):
            reglages, ecartes = stabilite.reglages_chiffres(p["config_champion"])
            textes, _ = stabilite._textes(p["config_champion"], RACINE)
        lus = []
        for x in p.get("voisins") or []:
            sv = score.calculer(x["table"], periode, detail=True, levier_max=levier_max)
            recopie = sv.get("empreinte_table") == sc.get("empreinte_table")          # la liste du champion n'est voisine de rien
            lus.append({"parametre": x.get("parametre"), "valeur": x.get("valeur"),
                        "gains": sv["_gains"] if sv.get("verdict") == "OK" and not recopie else None})
        r = stabilite.reglages_voisins(sc["_gains"], lus, reglages, p.get("bornes"), p.get("sans_voisin"))
        return {**r, "nombres_ecartes": ecartes, "textes_de_la_configuration": textes, "bornes_declarees": p.get("bornes") or {}}

    v = essayer(voisins, {"ok": False}) if ok_juge else {"ok": False}
    lien = p["temoins"].get("reglages") if isinstance(p.get("temoins"), dict) else p.get("reglages_lies")      # refait pendant l'ouverture, puis relu
    lien = lien if isinstance(lien, dict) else {"ok": False, "detail": "jamais vérifié"}
    ligne(7, "Ne repose pas sur un réglage exact", lien.get("ok") is True and v.get("ok") is True and (int(v.get("n_voisins") or 0) >= 2 or v.get("reglages") == {}),
          f"{v.get('part_reglages_qui_tiennent')} des {v.get('n_reglages')} réglages tiennent ({v.get('n_voisins')} voisins) ; "
          f"incomplets : {v.get('reglages_sans_les_deux_cotes')} ; perdants : {v.get('voisins_perdants')} ; "
          f"invalides : {v.get('voisins_invalides')} ; nombres écartés des réglages : {v.get('nombres_ecartes') or 'aucun'} ; limites déclarées : "
          f"{v.get('bornes_declarees') or 'aucune'} ; bot de l'étape 8 et ses voisins : {lien.get('detail')} {v.get('raison', '')} {v.get('erreur', '')}")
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
    bot = ouvertures[0].get("empreinte_bot") if n_ouv == 1 and isinstance(ouvertures[0], dict) else None
    rap = essayer(lambda: dict(zip(("ok", "detail"), rapport_mt5(p, table, bot))), {"ok": False, "detail": ""})
    mt5 = p.get("origine_trades") == "testeur_mt5" and c.get("statut") == "IDENTIQUE" and rap["ok"]
    ligne(10, "Épreuve passée dans le testeur MT5 avec le .ex5 final", mt5,
          f"origine des trades : {p.get('origine_trades')} ; concordance : {c.get('statut')} "
          f"(trades communs {c.get('part_trades_communs')}, écart {c.get('ecart_relatif_des_rendements')}) {c.get('raison', '')} {c.get('erreur', '')} ; "
          f"{rap.get('detail')} {rap.get('erreur', '')}")
    manquantes = [x["numero"] for x in lignes if not x["ok"]]
    valide = not manquantes
    attente = (manquantes == [10]) and p.get("action_proprietaire") is True
    resume_score = {k: sc.get(k) for k in ("verdict", "score", "croissance_jour_pb", "gain_jour_moyen_pb", "n_jours", "n_trades",
                                           "trades_par_jour", "gagnants_par_jour", "win_rate", "part_journees_gagnantes",
                                           "perte_max", "premier_jour", "dernier_jour", "empreinte_table")}
    return {"juge": "outils/verdict_final.py", "verdict": VALIDE if valide else NON_VALIDE, "lignes": lignes,
            "lignes_manquantes": manquantes, "en_attente_du_proprietaire": bool(attente),
            "seuils": {"temoin_p": SEUIL_TEMOIN, "dsr": SEUIL_DSR, "frais_durs": FACTEUR_FRAIS_DURS}, "tirages": t.get("origine_des_tirages"),
            "levier_max": levier_max,
            "score": resume_score, "temoins": {k: x for k, x in t.items() if k not in ("jour_et_sens", "jour_seul")},
            "dsr": {k: x for k, x in d.items() if k != "compte"}, "essais": d.get("compte"), "frais_durs": fd,
            "voisins": {k: x for k, x in v.items() if k != "voisins"}, "concordance_mt5": c, "_tirages": tirages}


# ------------------------------------------------------------------ dossier de l'épreuve
def _sha(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def fichiers_pieces(dossier: Path) -> list[str]:
    """Noms des fichiers du dossier désignés par epreuve.json (tables, décisions, voisins, configuration)."""
    e = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8"))
    noms = ["epreuve.json"] + [e[k] for k in ("table", "table_frais_durs", "table_moteur", "decisions", "config_champion", "rapport_mt5") if e.get(k)]
    noms += [x["table"] for x in e.get("voisins") or [] if x.get("table")]
    return noms


def charger_pieces(dossier: Path, avec_marche: bool = True) -> dict:
    """Charge les pièces décrites par <dossier>/epreuve.json.

    avec_marche : lit le marché par le gardien (zone scellée OUVERTE exigée) pour tirer les témoins ; sinon les
    tirages gardés dans <dossier>/temoins.json sont relus."""
    e = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8"))
    p: dict = {k: e.get(k) for k in ("symbole", "periode", "bornes", "sans_voisin", "origine_trades", "action_proprietaire", "sha256_rapport_mt5", "sha256_ex5")}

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
    if e.get("rapport_mt5") and (dossier / e["rapport_mt5"]).is_file():
        p["rapport_mt5"] = (dossier / e["rapport_mt5"]).read_bytes()
    if avec_marche:
        from labo import marche
        p["marche"] = marche.charger(e["symbole"], e["periode"][0], e["periode"][1], scenario="base", motif="épreuve finale (étape 10)", regard_controle=REGARD)
        p["parametres_moteur"] = marche.parametres_moteur()
    elif (dossier / "temoins.json").exists():
        p["temoins"] = json.loads((dossier / "temoins.json").read_text(encoding="utf-8"))
    return p


def _racine() -> Path:
    from outils import boucle
    return Path(boucle.RACINE)


def _fiche_de_l_etape_8() -> dict:
    j = json.loads((_racine() / "rapports" / "etape8" / "champion.json").read_text(encoding="utf-8"))
    if not isinstance(j, dict):
        raise ValueError("rapports/etape8/champion.json illisible")
    return j


def defauts_du_bot(dossier: Path) -> list[str]:
    """Le bot présenté est-il celui de l'étape 8 ? Même indice, même configuration à l'octet près, mêmes voisins, mêmes limites."""
    from outils import empreintes
    try:
        e, f = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8")), _fiche_de_l_etape_8()
        config = _racine() / f["config_champion"]
        fiche = _racine() / "rapports" / "etape8" / "champion.json"
        d = [f"étape 8, {x.name} : pas celui enregistré dans git" for x in (fiche, config) if empreintes.tete_git(x) != x.read_bytes()]
        d += [] if _sha(dossier / e["config_champion"]) == _sha(config) else ["la configuration n'est pas celle du champion de l'étape 8"]
        reglages = [sorted((str(x.get("parametre")), float(x.get("valeur"))) for x in j.get("voisins") or []) for j in (e, f)]
        d += [] if reglages[0] == reglages[1] else ["les réglages voisins ne sont pas ceux de l'étape 8"]
        return d + [f"{k} : pas celui de l'étape 8" for k in ("symbole", "bornes", "sans_voisin") if (e.get(k) or None) != (f.get(k) or None)]
    except Exception as x:                           # fiche absente, ou d'une autre forme
        return [f"champion de l'étape 8 illisible : {type(x).__name__} : {x}"]


def _lier_les_reglages(p: dict) -> dict:
    """Pendant l'ouverture : le générateur de l'étape 8 redonne la liste du champion et celle de chaque voisin sur la zone scellée."""
    from outils import porte
    table = p.get("table_moteur") if p.get("origine_trades") == "testeur_mt5" else p.get("table")
    tables = {"champion": table} | {f"{x['parametre']} = {x['valeur']}": x["table"] for x in p["voisins"]}
    n = np.shape(p["ordres"]["t_dec"])
    decisions = {k: np.asarray(p["ordres"][k]) for k in ("t_dec", "sens", "tp", "sl", "duree_max")} | {"fraction": np.broadcast_to(np.asarray(p["fraction"], dtype=np.float64), n)}
    try:
        ok, detail = porte.lier_les_reglages(_fiche_de_l_etape_8(), _racine(), periode=list(p["periode"]), tables=tables, decisions=decisions, regard=REGARD)
    except Exception as x:                           # porte.Refus compris
        ok, detail = False, f"{type(x).__name__} : {x}"
    return {"ok": ok is True, "detail": detail}


def _defauts_du_testeur(dossier: Path, e: dict) -> list[str]:
    """Liste du testeur recopiée du moteur, ou rapport qui n'est pas le sien : dit avant de consommer l'unique verdict."""
    if e.get("origine_trades") != "testeur_mt5":
        return []
    if _sha(dossier / e["table"]) == _sha(dossier / e["table_moteur"]):
        return ["la liste du testeur est le fichier du moteur, recopié"]
    faux = defauts_du_rapport((dossier / e["rapport_mt5"]).read_bytes(), score.lire_table(dossier / e["table"]))
    return [f"rapport du testeur : {faux}"] if faux else []


def defauts_du_dossier(dossier: Path) -> list[str]:
    """Ce qui manque au dossier, sans rien calculer : l'inscription du verdict est définitive, une pièce oubliée ne doit pas la consommer."""
    try:
        e = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8"))
        noms = [e.get(k) for k in ("table", "table_frais_durs", "decisions", "config_champion")]
        noms += [e.get(k) for k in ("table_moteur", "rapport_mt5")] if e.get("origine_trades") == "testeur_mt5" else []
        noms += [x["table"] for x in e.get("voisins") or []]
        manque = [str(x) for x in noms if not isinstance(x, str) or not (dossier / x).is_file()]
        d = [f"pièces absentes : {manque}"] if manque else []
        d += [] if e.get("origine_trades") in ("testeur_mt5", "moteur") else [f"origine_trades : {e.get('origine_trades')!r}"]
        score.levier_du_compte(e["symbole"])
        ok, detail = _periode_annoncee(tuple(e.get("periode") or ()))
        d += [] if ok else [detail]
        if not manque:
            d += defauts_du_bot(dossier) + _defauts_du_testeur(dossier, e)
        if not d:
            charger_pieces(dossier, avec_marche=False)
        return d
    except Exception as x:                           # fichier illisible ou d'une autre forme
        return [f"dossier illisible : {type(x).__name__} : {x}"]


def lignes_excusees(racine: Path = RACINE) -> dict[str, list[str]]:
    """{étape : lignes excusées} des portes franchies par « limite atteinte » (à citer en tête de VERDICT.md)."""
    res = {}
    for f in sorted((Path(racine) / "rapports" / "portes").glob("porte_*.json")):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
            res |= {str(int(j["etape"])): [str(x) for x in j["limite_atteinte"]["lignes"]]} if j.get("limite_atteinte") else {}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return dict(sorted(res.items(), key=lambda x: int(x[0])))


def etapes_par_limite(racine: Path = RACINE) -> list[int]:
    """Étapes dont la porte a été franchie par « limite atteinte »."""
    return [int(n) for n in lignes_excusees(racine)]


def _empreintes_des_pieces(dossier: Path) -> dict:
    return {nom: (_sha(dossier / nom) if (dossier / nom).exists() else None) for nom in fichiers_pieces(dossier)}


def _jugement_inscrit() -> dict:
    j = scelle.lire_registre().get("jugement")
    return j if isinstance(j, dict) else {}


def _toutes_les_pieces(dossier: Path) -> dict:
    """Empreintes des pièces du dossier et des tirages gardés pendant l'ouverture (temoins.json)."""
    temoins = dossier / "temoins.json"
    return _empreintes_des_pieces(dossier) | {"temoins.json": _sha(temoins) if temoins.exists() else None}


def _exiger_les_pieces_inscrites(dossier: Path) -> None:
    """Rien n'est montré avant l'inscription du verdict, ni pour d'autres pièces que celles qui y sont inscrites, tirages compris."""
    gardees = _jugement_inscrit().get("pieces")
    if not isinstance(gardees, dict) or not isinstance(scelle.lire_registre().get("verdict"), dict):
        raise scelle.VerdictRefuse("Aucun verdict inscrit au registre du scellé : une relecture sans le marché ne montre rien avant lui.")
    ici = _toutes_les_pieces(dossier)
    changees = [k for k in sorted(set(ici) | set(gardees)) if gardees.get(k) is None or gardees.get(k) != ici.get(k)]
    if changees:
        raise scelle.VerdictRefuse(f"Ces pièces ne sont pas celles du verdict inscrit : {', '.join(changees[:5])}.")


def _exiger_le_verdict_inscrit(res: dict) -> None:
    """Une relecture redonne le verdict et les lignes fausses du registre, ou elle est refusée sans rien montrer."""
    reg = scelle.lire_registre()
    if (reg["verdict"].get("verdict"), _jugement_inscrit().get("lignes_fausses")) != (res["verdict"], res["lignes_manquantes"]):
        raise scelle.VerdictRefuse("La relecture ne redonne pas le verdict et les lignes fausses inscrits au registre du scellé.")


def _refuser_un_second_calcul(pieces: dict) -> None:
    """Le premier calcul fait sur le marché scellé est le seul (`scelle.inscrire_verdict` garde ses pièces). Avant même de
    calculer : un dossier dont une pièce a changé depuis est refusé, et la tentative est comptée."""
    with scelle._modifier() as reg:
        premier = reg.get("jugement")
        meme = premier is None or all((premier.get("pieces") or {}).get(k) == h for k, h in pieces.items())
        if not meme:
            reg["nb_refus_verdict"] = reg.get("nb_refus_verdict", 0) + 1
    if not meme:
        raise scelle.VerdictRefuse("Un premier calcul est déjà inscrit au registre avec d'autres pièces : l'épreuve ne se rejoue pas.")


def liste_aux_frais_durs(marche: dict, ordres: dict, fraction, parametres_moteur: dict) -> pd.DataFrame:
    """La liste d'ordres des mêmes décisions, rejouées par le moteur sur le même marché (coûts « base ») avec un spread multiplié par
    FACTEUR_FRAIS_DURS. C'est cette liste que le dossier de l'épreuve doit présenter (« table_frais_durs »)."""
    from labo import marche as _marche, moteur
    dur = {**marche, "demi": np.asarray(marche["demi"], dtype=np.float64) * FACTEUR_FRAIS_DURS}
    o = {k: np.asarray(v) for k, v in ordres.items()}
    o["t_limite"] = _marche.limites(marche, np.asarray(o["t_dec"], dtype=np.int64), marche["symbole"])["t_limite"]
    return moteur.vers_table(moteur.simuler(dur, o, **parametres_moteur), o, fraction=fraction, sec=marche["sec"])


def _refaire_les_frais_durs(p: dict) -> pd.DataFrame:
    """La liste aux frais durs refaite par le juge. Celle du dossier doit être la même, à l'arrondi près ; sinon rien n'est inscrit."""
    from outils import rejouer_ticks
    try:
        fraction = np.broadcast_to(np.asarray(p["fraction"], dtype=np.float64), np.shape(p["ordres"]["t_dec"]))
        refaite = liste_aux_frais_durs(p["marche"], p["ordres"], fraction, p["parametres_moteur"])
        ok, detail = rejouer_ticks.meme_liste(refaite, p["table_frais_durs"])
    except (AttributeError, KeyError, TypeError, ValueError) as x:
        ok, detail = False, f"{type(x).__name__} : {x}"
    if not ok:
        raise scelle.VerdictRefuse(f"Verdict non inscrit : la liste aux frais durs n'est pas celle que donnent les décisions avec le spread × {FACTEUR_FRAIS_DURS:g} ({detail[:300]}).")
    return refaite


def _juger_sur_le_marche(dossier: Path) -> tuple[dict, bytes | None]:
    """Le verdict calculé sur le marché scellé. Rend (verdict, contenu de temoins.json). Panne ou bot étranger : rien n'est montré, rien n'est inscrit."""
    p = charger_pieces(dossier, True)
    p["reglages_lies"] = _lier_les_reglages(p)
    if not p["reglages_lies"]["ok"]:
        raise scelle.VerdictRefuse(f"Verdict non inscrit : les listes ne sortent pas du bot de l'étape 8 ({p['reglages_lies']['detail'][:300]}).")
    p["table_frais_durs"] = _refaire_les_frais_durs(p)
    res = calculer_verdict(p)
    tirages = res.pop("_tirages")
    if res["tirages"] != TIRES and res["score"]["verdict"] == "OK":
        raise scelle.VerdictRefuse(f"Verdict non inscrit : les témoins n'ont pas été tirés sur le marché de l'épreuve ({res['lignes'][1]['detail'][-300:]}).")
    gardes = {k: _ecrire_temoin(x) for k, x in tirages.items()} | {"reglages": p["reglages_lies"]}
    return res, json.dumps(gardes, default=float, ensure_ascii=False).encode("utf-8")


def juger_dossier(dossier: Path, avec_marche: bool = True) -> dict:
    """Verdict d'un dossier d'épreuve. Avec le marché : le verdict, l'empreinte de toutes les pièces et les lignes fausses sont inscrits au
    registre du scellé avant que rien ne soit écrit ou rendu (`scelle.VerdictRefuse` si un autre calcul y est déjà), puis les tirages
    vont dans temoins.json. Sans le marché : seulement pour les pièces du verdict inscrit."""
    from outils import empreintes
    dossier = Path(dossier)
    if avec_marche:
        _refuser_un_second_calcul(_empreintes_des_pieces(dossier))
        res, temoins = _juger_sur_le_marche(dossier)
        pieces = _empreintes_des_pieces(dossier) | {"temoins.json": hashlib.sha256(temoins).hexdigest()}
        table = json.loads((dossier / "epreuve.json").read_text(encoding="utf-8"))["table"]
        res["inscription"] = scelle.inscrire_verdict(pieces[table], res["verdict"], pieces, res["lignes_manquantes"], dossier)
        (dossier / "temoins.json").write_bytes(temoins)
    else:
        _exiger_les_pieces_inscrites(dossier)
        res = calculer_verdict(charger_pieces(dossier, False))
        res.pop("_tirages")
        _exiger_le_verdict_inscrit(res)
        pieces = _toutes_les_pieces(dossier)
    res["pieces"] = pieces
    res["etapes_par_limite_atteinte"], res["lignes_excusees"] = etapes_par_limite(), lignes_excusees()
    res["empreinte_juges"] = empreintes.empreinte_globale()
    return res


def relire(dossier: Path, verdict_enregistre: dict) -> dict:
    """Pour la porte de l'étape 10 : relance le juge sans le marché et compare au verdict enregistré."""
    ecarts = []
    try:
        recalc = juger_dossier(dossier, avec_marche=False)
        ecarts += defauts_du_bot(dossier)
        avant = {x.get("numero"): x.get("ok") for x in verdict_enregistre.get("lignes") or [] if isinstance(x, dict)}
        pieces = dict(verdict_enregistre.get("pieces") or {})
        if verdict_enregistre.get("verdict") != recalc["verdict"]:
            ecarts.append(f"verdict enregistré {verdict_enregistre.get('verdict')!r}, recalculé {recalc['verdict']!r}")
        ecarts += [f"ligne {x['numero']} : enregistrée {avant.get(x['numero'])}, recalculée {x['ok']}" for x in recalc["lignes"] if avant.get(x["numero"]) is not x["ok"]]
        ecarts += [f"pièce modifiée depuis le verdict : {nom}" for nom, h in pieces.items() if recalc["pieces"].get(nom) != h]
        ecarts += ["pièces absentes du verdict enregistré"] if set(recalc["pieces"]) - set(pieces) else []
    except Exception as e:
        return {"ok": False, "ecarts": [f"dossier ou verdict illisible : {type(e).__name__} : {e}"], "verdict": None}
    return {"ok": not ecarts, "ecarts": ecarts, "verdict": recalc["verdict"], "en_attente_du_proprietaire": recalc["en_attente_du_proprietaire"]}


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("dossier", help="dossier des pièces de l'épreuve (contient epreuve.json)")
    a.add_argument("--sortie", default=None)
    a.add_argument("--sans-marche", action="store_true", help="relecture : reprend les tirages gardés pendant l'ouverture ; n'inscrit rien")
    x = a.parse_args()
    defauts = defauts_du_dossier(Path(x.dossier))
    if defauts:
        print("DOSSIER REFUSÉ, rien n'a été calculé ni inscrit : " + " ; ".join(defauts))
        return 1
    try:
        res = juger_dossier(Path(x.dossier), avec_marche=not x.sans_marche)
    except (Exception, SystemExit) as e:             # verdict déjà inscrit, scellé fermé, pièce illisible : refus, jamais une erreur
        print(f"VERDICT REFUSÉ : {type(e).__name__} : {e}")
        return 1
    if x.sortie:
        Path(x.sortie).parent.mkdir(parents=True, exist_ok=True)
        Path(x.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    if res["etapes_par_limite_atteinte"]:
        for n, lignes in res["lignes_excusees"].items():
            print(f"À citer en tête de VERDICT.md : étape {n} passée par « limite atteinte », lignes excusées : " + " ; ".join(lignes))
    for l in res["lignes"]:
        print(("[OUI] " if l["ok"] else "[NON] ") + f"{l['numero']:>2}. {l['critere']} — {l['detail']}")
    print("VERDICT :", res["verdict"] + (" (en attente du propriétaire)" if res["en_attente_du_proprietaire"] else ""))
    return 0 if res["verdict"] == VALIDE else 1


if __name__ == "__main__":
    sys.exit(main())
