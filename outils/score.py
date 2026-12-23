"""JUGE — le score du projet ScalpIA (§3), construit en premier, testé, puis figé par empreinte SHA-256.

    Gain du jour = nombre de trades × (win rate × gain moyen − (1 − win rate) × perte moyenne − frais)

Définition exacte utilisée ici (tous les montants sont en fraction du capital du début de journée) :

  * rendement d'un ordre     r = fraction × ( sens × (prix_sortie − prix_entree) / prix_entree − frais_frac )
        - prix_entree / prix_sortie sont les prix réellement exécutés (ask à l'achat, bid à la vente :
          le spread et le slippage y sont déjà) ; frais_frac = commission + swap + frais divers, en fraction du notionnel ;
        - fraction = notionnel de l'ordre / capital (la règle de taille fait partie de ce qui est jugé).
  * un trade découpé en plusieurs ordres compte pour UN trade. C'est le juge qui reconstruit les trades : des ordres
    de même sens qui se chevauchent dans le temps, ou qui se suivent à ECART_MEME_TRADE secondes au plus (sortie de
    l'un, puis entrée du suivant), forment un seul trade, quelle que soit la colonne `groupe` ; sa taille est la plus
    grande exposition ouverte à la fois par ses ordres (des ordres qui se suivent ne s'additionnent pas) ;
    un `groupe` déclaré sur des ordres qui ne se chevauchent pas est refusé (il fondrait une perte dans des gains) ;
  * un trade est gagnant si son rendement net est > 0 (après spread, commission, slippage et swap) ;
  * une position encore ouverte à la fin est valorisée au dernier prix : si elle perd, c'est une perte ;
  * gain du jour d = somme des rendements des trades clôturés pendant la journée de séance d ;
    les journées sans trade comptent pour 0. La liste des journées est construite par le juge à partir de la période
    annoncée : tous les jours de semaine du serveur, sauf le 25 décembre et le 1ᵉʳ janvier (un jour où l'indice est
    fermé rapporte zéro, et il compte) ;
  * capital réinvesti : capital(d+1) = capital(d) × (1 + gain du jour d). Ce qui compte est donc la croissance
    composée, c'est-à-dire la moyenne de log(1 + gain du jour) : une taille multipliée par 400 multiplie la moyenne
    arithmétique par 400 mais ruine le compte.

  SCORE = borne basse à 2,5 % (bootstrap stationnaire) du gain du jour à capital réinvesti :
          exp( borne basse de la moyenne de log(1 + gain du jour) ) − 1, en points de base (pb) du capital par jour.
          Sur une période courte (moins de 500 journées), la borne est prise à 1 % : à 2,5 %, le bootstrap y voit trop
          de faux gains pour un scalpeur à pertes rares et journées liées (outils/stats.py, `niveau_prudent`).
  À score équivalent, la version qui fait le plus de trades gagnants (de taille normale) par jour l'emporte
  (départage appliqué par outils/comparer.py). « Taille normale » : au moins 10 % de la taille de référence, qui est
  la médiane des tailles pondérée par la taille — une poussière de trades minuscules ne compte pas, même nombreuse.

Refus (verdict « REJET », score absent) :
  * colonne manquante (les frais `frais_frac` compris : 0 s'il n'y en a pas, mais écrit), valeur absente, non finie ou
    en texte, frais négatifs, sens autre que +1 / −1, prix ou taille ≤ 0 ;
  * lignes d'ordres identiques répétées (mêmes instants, prix, sens, taille, frais, stop et objectif) ;
  * pratique interdite du §6 (outils/interdits.py) ;
  * `groupe` qui réunit des ordres qui ne se chevauchent pas ;
  * exposition simultanée supérieure au levier du compte, rapportée au capital du début de journée OU, à l'ouverture
    d'un ordre, à ce qu'il en reste après les pertes déjà encaissées dans la journée ; compte ruiné (perte de 100 %
    du capital dans une journée). La règle vaut à l'ouverture : une position déjà ouverte n'est pas rejugée quand une
    perte survient ensuite. Une taille fixe au plafond dépasse donc le levier dès la première perte du jour :
    `plafonner_tailles` donne les tailles qu'un robot pourrait vraiment ouvrir ;
  * ordres en dehors de la période annoncée ; période trouée (un jour ouvrable manque entre la première et la dernière
    journée), qu'elle soit donnée en périodes ou en journées ;
  * période ou ordres dans la zone scellée verrouillée, ou dans la zone de contrôle sans regard déclaré
    (`regard_controle=(étape, motif)`) : la demande passe par le gardien (outils/scelle.py). Une fois le scellé utilisé
    et refermé, seule la période annoncée à l'ouverture peut être notée de nouveau (la porte recalcule le verdict).
Verdict « TROP_COURT » (score indicatif seulement) : moins de 100 journées.

On vérifie l'identité  moyenne(gain du jour) = N/jour × (WR × G − (1 − WR) × P)  avec G et P nets de frais,
et on publie aussi la décomposition brute : gain brut moyen, frais moyens (spread + autres) par trade.

Format de la table des ordres (pandas DataFrame, une ligne par ordre exécuté) :
    t_entree, t_sortie (secondes Unix UTC) · sens (+1 / −1) · prix_entree, prix_sortie · fraction
    frais_frac (obligatoire) · sl_initial, sl_final (prix du stop, obligatoires) · motif (texte de la sortie, obligatoire)
    cout_spread_frac (obligatoire : spread payé, en fraction du notionnel) — le juge des interdits rejette une liste
    où sl_final, motif ou cout_spread_frac manque ou a une valeur absente
    tp (prix de l'objectif, facultatif, mais à remplir quand la stratégie a plusieurs genres de trades : sans lui, de gros
    trades à grand objectif peuvent être pris à tort pour une martingale) · groupe (facultatif)
    ouvert_fin (bool, défaut False)
    silence (bool, facultatif, rempli seulement par les moteurs : moteur.vers_table, rejouer_ticks.table_au_tick) : l'ordre a
    traversé un arrêt imprévu de la source. Sans cette marque, une position gardée d'une séance à l'autre est refusée ; une
    marque fausse est refusée par le rejeu au tick. La perte de ces ordres est comptée comme les autres

    python outils/score.py ordres.parquet --periode 2021-01-01 2025-12-01 --etape 3 --indice USTEC --sortie rapports/etape3/score.json

`--indice` : la liste est jugée avec le levier que le compte donne sur cet indice (`levier_du_compte`) ; sans lui, avec LEVIER_MAX.
L'étape de l'essai est celle du tour de boucle ouvert : sans tour qui permette de trancher, la commande refuse AVANT de calculer.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import heapq
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import essais, interdits, scelle, stats  # noqa: E402
from outils.temps import _jours_civils, date_iso, debut_journee, jour_de_seance  # noqa: E402

COLONNES = ["t_entree", "t_sortie", "sens", "prix_entree", "prix_sortie", "fraction", "frais_frac", "sl_initial"]
FACULTATIVES = ["sl_final", "tp", "cout_spread_frac"]     # colonnes de nombres que la table peut ne pas avoir
CAPITAL_REFERENCE = 2000.0
PB = 1e4
JOURS_MIN = 100             # en dessous, le score ne permet pas de conclure
LEVIER_MAX = 20.0           # levier du compte visé sur les grands indices (entité européenne) : exposition / capital
LEVIER_DE_TAILLE = 19.5     # plafond conseillé pour fixer les tailles : 2,5 % de marge sous celui du juge
FICHE_DES_INDICES = RACINE / "labo" / "config" / "indices_fusion.json"
ECART_MEME_TRADE = 2        # secondes : une ré-entrée de même sens aussi rapide continue le même trade
SECONDES_MAX = 4_102_444_800   # 1ᵉʳ janvier 2100 : au-delà, l'instant n'est pas en secondes (millisecondes ?)
JOUR_MAX = SECONDES_MAX // 86400
TAILLE_NORMALE = 0.10       # un trade « de taille normale » pèse au moins 10 % de la taille de référence des trades


# ------------------------------------------------------------------ outils communs
def empreinte_table(tr: pd.DataFrame) -> str:
    """Empreinte SHA-256 du contenu d'une table d'ordres (colonnes triées par nom, ordre des lignes compris) ; ValueError
    si une colonne contient autre chose que des valeurs simples (une liste, un dictionnaire)."""
    cols = sorted(str(c) for c in tr.columns)
    h = hashlib.sha256(("|".join(cols) + f"|{len(tr)}").encode("utf-8"))
    if len(tr):
        t = tr.copy()
        t.columns = [str(c) for c in t.columns]
        try:
            h.update(pd.util.hash_pandas_object(t[cols], index=False).to_numpy().tobytes())
        except (TypeError, ValueError, OverflowError) as e:
            raise ValueError(f"liste d'ordres illisible : une colonne ne contient pas que des valeurs simples ({e})") from None
    return h.hexdigest()


def _jour_iso(iso: str) -> int:
    return (_dt.date.fromisoformat(str(iso)) - _dt.date(1970, 1, 1)).days


def _ouvrables(j0: int, j1: int) -> np.ndarray:
    """Journées de séance de [j0, j1) : jours de semaine du serveur, sauf le 25 décembre et le 1ᵉʳ janvier."""
    if j1 <= j0:
        return np.zeros(0, np.int64)
    j = np.arange(int(j0), int(j1), dtype=np.int64)
    j = j[(j + 3) % 7 < 5]
    a0 = _dt.date(1970, 1, 1) + _dt.timedelta(days=int(j0))
    a1 = _dt.date(1970, 1, 1) + _dt.timedelta(days=int(j1))
    annees = np.arange(a0.year - 1, a1.year + 2)
    fermes = np.concatenate([_jours_civils(annees, 1, 1), _jours_civils(annees, 12, 25)])
    return j[~np.isin(j, fermes)]


def _lire_periode(periode) -> tuple[np.ndarray, np.ndarray]:
    """(journées de séance, jours civils couverts) d'une période ; ValueError si elle est invalide ou trouée."""
    if isinstance(periode, (tuple, list)) and len(periode) == 2 and all(isinstance(x, str) for x in periode):
        periode = [tuple(periode)]
    if isinstance(periode, (tuple, list)) and len(periode) > 0 and all(
            isinstance(x, (tuple, list)) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in periode):
        bornes = [(_jour_iso(a), _jour_iso(b)) for a, b in periode]
        if not all(0 <= a < b <= JOUR_MAX for a, b in bornes):
            raise ValueError("période invalide : chaque période commence avant de finir (fin exclue), entre 1970 et 2100")
        couverts = np.unique(np.concatenate([np.arange(a, b, dtype=np.int64) for a, b in bornes]))
        j = np.unique(np.concatenate([_ouvrables(a, b) for a, b in bornes]))
    else:
        brut = np.asarray(periode)
        if brut.ndim != 1 or brut.shape[0] == 0 or not np.issubdtype(brut.dtype, np.number) or np.iscomplexobj(brut) \
                or not np.isfinite(brut.astype(np.float64)).all() or brut.min() < 0 or brut.max() > JOUR_MAX:
            raise ValueError("période invalide : donner (début, fin), une liste de périodes ou une liste de journées")
        j = couverts = np.unique(brut.astype(np.int64))
    if j.shape[0]:
        attendues = _ouvrables(int(j[0]), int(j[-1]) + 1)
        manquantes = attendues[~np.isin(attendues, j)]
        if manquantes.shape[0]:
            raise ValueError(f"liste de journées trouée : {manquantes.shape[0]} jours ouvrables manquent entre "
                             f"{date_iso(j[0])} et {date_iso(j[-1])} (ex. {date_iso(manquantes[0])})")
    return j, couverts


def journees(periode) -> np.ndarray:
    """Journées de séance d'une période, construites par le juge.

    periode : ("AAAA-MM-JJ", "AAAA-MM-JJ") — fin exclue —, une liste de telles paires, ou une liste d'identifiants de
    journées. Sous toutes ces formes, aucun jour ouvrable ne doit manquer entre la première et la dernière journée
    (sinon ValueError : on ne retire pas les mauvaises journées)."""
    return _lire_periode(periode)[0]


def _garde_des_zones(jours: np.ndarray, periode, te: np.ndarray, ts: np.ndarray, regard_controle, indice: str | None = None) -> list[str]:
    """Passe la période ET les instants des ordres au gardien (outils/scelle.py) ; renvoie les refus. Un regard déclaré
    sous une étape qui n'existe pas est refusé, et rien n'est inscrit."""
    debut, fin = (int(x) for x in debut_journee([int(jours[0]), int(jours[-1]) + 1]))
    if te.shape[0]:
        debut, fin = min(debut, int(te.min())), max(fin, int(ts.max()) + 1)
    try:
        if regard_controle is not None:
            essais.etape_valide(regard_controle[0])
        if fin > scelle.debut_scelle() and debut >= scelle.debut_scelle():
            reg = scelle.lire_registre()
            annonce = periode[0] if len(periode) == 1 else periode                  # une seule période, écrite seule ou en liste
            if reg["etat"] == "UTILISE" and [list(annonce)] == [x.get("periode") for x in reg["ouvertures"]]:
                return []                            # l'épreuve est finie : la porte en recalcule le verdict, rien d'autre
        scelle.verifier(debut, fin, "juge du score", regard_controle, indice=indice)
    except (scelle.AccesScelleRefuse, scelle.AccesControleRefuse) as e:
        return [str(e)]
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as e:
        return [f"regard déclaré ou registre du scellé illisible : {type(e).__name__} {e}"]
    return []


def _nombre(tr: pd.DataFrame, nom: str) -> np.ndarray:
    return pd.to_numeric(tr[nom], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)


def valider(tr: pd.DataFrame) -> list[str]:
    """Contrôle des valeurs, AVANT tout calcul : une valeur absente ou absurde ne doit jamais effacer une perte."""
    raisons: list[str] = []
    if len(tr) == 0:
        return raisons
    for nom in ("sl_initial", *FACULTATIVES):            # absent (vide) : les interdits en jugent ; du texte : illisible
        if nom in tr.columns:
            k = int((tr[nom].notna().to_numpy(bool) & np.isnan(_nombre(tr, nom))).sum())
            if k:
                raisons.append(f"{nom} : {k} valeurs illisibles (nombres attendus)")
    if "ouvert_fin" in tr.columns and not tr["ouvert_fin"].isin([True, False]).all():
        raisons.append("ouvert_fin : vrai ou faux attendu sur chaque ordre")
    v = {nom: _nombre(tr, nom) for nom in ("t_entree", "t_sortie", "sens", "prix_entree", "prix_sortie", "fraction")}
    for nom, x in v.items():
        k = int((~np.isfinite(x)).sum())
        if k:
            raisons.append(f"{nom} : {k} valeurs absentes ou non finies")
    te, ts = v["t_entree"], v["t_sortie"]
    fini = np.isfinite(te) & np.isfinite(ts)
    if ((te != np.floor(te)) | (ts != np.floor(ts)))[fini].any():
        raisons.append("instants d'entrée ou de sortie non entiers (secondes Unix attendues)")
    if ((te < 0) | (te > SECONDES_MAX) | (ts < 0) | (ts > SECONDES_MAX))[fini].any():
        raisons.append("instants d'entrée ou de sortie hors de toute époque possible (secondes Unix attendues)")
    if (ts < te)[fini].any():
        raisons.append(f"exécution impossible : {int((ts < te)[fini].sum())} sorties avant l'entrée")
    s = v["sens"]
    if (~np.isin(s, (-1.0, 1.0)) & np.isfinite(s)).any():
        raisons.append(f"sens invalide (ni +1 ni −1) sur {int((~np.isin(s, (-1.0, 1.0)) & np.isfinite(s)).sum())} ordres")
    for nom in ("prix_entree", "prix_sortie"):
        if (v[nom][np.isfinite(v[nom])] <= 0).any():
            raisons.append(f"exécution impossible : {nom} nul ou négatif")
    if (v["fraction"][np.isfinite(v["fraction"])] <= 0).any():
        raisons.append("taille invalide (fraction du capital nulle ou négative)")
    for nom in ("frais_frac", "cout_spread_frac"):
        if nom in tr.columns:
            x = _nombre(tr, nom)
            if (~np.isfinite(x)).any():
                raisons.append(f"{nom} : {int((~np.isfinite(x)).sum())} valeurs absentes ou non finies")
            elif (x < 0).any():
                raisons.append(f"{nom} négatif sur {int((x < 0).sum())} ordres (des frais négatifs effacent les pertes)")
    if "groupe" in tr.columns and tr["groupe"].isna().any():
        raisons.append(f"groupe absent sur {int(tr['groupe'].isna().sum())} ordres")
    return raisons


def _en_nombres(tr: pd.DataFrame) -> pd.DataFrame:
    """La table avec toutes ses colonnes de nombres en flottants ordinaires (déjà validée) : les juges qui suivent n'ont
    plus à craindre un type inattendu (nombres rangés comme objets, entiers à valeurs absentes)."""
    noms = [c for c in COLONNES + FACULTATIVES if c in tr.columns]
    t = tr.assign(**{c: _nombre(tr, c) for c in noms})
    return t.assign(ouvert_fin=t["ouvert_fin"].astype(bool)) if "ouvert_fin" in t.columns else t


def _rendements_ordres(tr: pd.DataFrame) -> np.ndarray:
    pe = _nombre(tr, "prix_entree")
    brut = _nombre(tr, "sens") * (_nombre(tr, "prix_sortie") - pe) / pe
    return _nombre(tr, "fraction") * (brut - _nombre(tr, "frais_frac"))


def reconstruire_trades(te: np.ndarray, ts: np.ndarray, sens: np.ndarray) -> np.ndarray:
    """Numéro de trade de chaque ordre : des ordres de même sens qui se chevauchent dans le temps, ou dont l'un entre
    au plus ECART_MEME_TRADE secondes après la sortie de l'autre, forment un seul trade (sinon, couper un ordre en
    morceaux bout à bout multiplierait les trades gagnants)."""
    n = te.shape[0]
    ident = np.zeros(n, np.int64)
    suivant = 0
    for s in (-1.0, 1.0):
        idx = np.flatnonzero(sens == s)
        if idx.shape[0] == 0:
            continue
        o = idx[np.lexsort((ts[idx], te[idx]))]
        e, f = te[o], ts[o]
        nouveau = np.ones(o.shape[0], bool)
        if o.shape[0] > 1:
            fin_avant = np.maximum.accumulate(f)[:-1]
            nouveau[1:] = e[1:] > fin_avant + ECART_MEME_TRADE
        ident[o] = suivant + np.cumsum(nouveau) - 1
        suivant += int(nouveau.sum())
    return ident


def taille_de_reference(tailles: np.ndarray) -> float:
    """Taille « typique » des trades : médiane des tailles pondérée par la taille (la moitié du volume traité l'est
    par des trades au moins aussi gros). Une poussière de trades minuscules, même plus nombreux que les vrais trades,
    ne la déplace pas — alors qu'elle déplacerait la médiane simple."""
    t = np.sort(np.asarray(tailles, dtype=np.float64))
    if t.shape[0] == 0:
        return 0.0
    c = np.cumsum(t)
    return float(t[min(t.shape[0] - 1, int(np.searchsorted(c, 0.5 * c[-1], side="left")))])


def exposition_max(te: np.ndarray, ts: np.ndarray, frac: np.ndarray) -> float:
    """Plus grande somme des tailles (notionnel / capital) ouvertes au même moment."""
    if te.shape[0] == 0:
        return 0.0
    t = np.concatenate([ts, te])
    d = np.concatenate([-frac, frac])
    sortie_d_abord = np.concatenate([np.zeros(ts.shape[0], np.int8), np.ones(te.shape[0], np.int8)])
    o = np.lexsort((sortie_d_abord, t))
    return float(max(np.cumsum(d[o]).max(), frac.max()))


def taille_des_trades(ident: np.ndarray, te: np.ndarray, ts: np.ndarray, frac: np.ndarray) -> np.ndarray:
    """Taille de chaque trade (numérotés de 0 à k − 1) : la plus grande somme des tailles de ses ordres ouverts en même
    temps. Une chaîne de cinquante ordres de taille 1 qui se suivent est un trade de taille 1, pas de taille 50."""
    n = te.shape[0]
    trade, t = np.concatenate([ident, ident]), np.concatenate([ts, te])
    d = np.concatenate([-frac, frac])
    o = np.lexsort((np.repeat([0, 1], n), t, trade))                 # par trade, par instant, sorties d'abord
    ouvert = pd.Series(d[o]).groupby(trade[o]).cumsum().to_numpy()
    taille = np.zeros(int(ident.max()) + 1)
    np.maximum.at(taille, trade[o], ouvert)
    np.maximum.at(taille, ident, frac)                               # un ordre fermé à la seconde où il s'ouvre pèse sa taille
    return taille


def exposition_reelle_max(te: np.ndarray, ts: np.ndarray, frac: np.ndarray, r: np.ndarray) -> float:
    """Plus grande exposition au moment où un ordre s'ouvre, rapportée au capital qui reste alors : celui du début de
    la journée moins les pertes nettes déjà encaissées ce jour-là (un gain net ne donne droit à rien de plus)."""
    if te.shape[0] == 0:
        return 0.0
    longs = ts > te                                          # un ordre fermé à la seconde où il s'ouvre ne pèse plus ensuite
    e, s = np.argsort(te[longs], kind="stable"), np.argsort(ts[longs], kind="stable")
    ce, cs = (np.concatenate([[0.0], np.cumsum(frac[longs][o])]) for o in (e, s))
    ouvert = ce[np.searchsorted(te[longs][e], te, side="right")] - cs[np.searchsorted(ts[longs][s], te, side="right")]
    ouvert = np.maximum(ouvert, frac)
    o = np.argsort(ts, kind="stable")
    cr = np.concatenate([[0.0], np.cumsum(r[o])])
    matin = debut_journee(jour_de_seance(te.astype(np.int64)))
    encaisse = cr[np.searchsorted(ts[o], te, side="right")] - cr[np.searchsorted(ts[o], matin, side="left")]
    return float((ouvert / np.maximum(1.0 + np.minimum(encaisse, 0.0), 1e-9)).max())


def levier_du_compte(indice: str) -> float:
    """Levier que le compte visé (particulier, entité européenne) donne sur cet indice : 20 sur les grands indices, 10 sur
    les autres (champ « levier_retenu » de labo/config/indices_fusion.json, à confirmer sur le compte). `indice` : nom du
    courtier (NAS100) ou symbole du laboratoire (USTEC). Un indice inconnu ou sans levier retenu est une erreur : jamais de
    valeur par défaut. À passer à `calculer(..., levier_max=...)` ; pour fixer les tailles, voir `levier_de_taille`."""
    from labo import horaires
    nom = horaires.nom_fusion(str(indice))
    lu = json.loads(FICHE_DES_INDICES.read_text(encoding="utf-8"))
    for cle in ("indices", nom, "levier_retenu"):            # une fiche mal formée (une liste au lieu d'un objet) est une erreur claire
        lu = lu.get(cle) if isinstance(lu, dict) else None
    levier = lu
    if isinstance(levier, bool) or not isinstance(levier, (int, float)) or not 1.0 <= float(levier) <= LEVIER_MAX:
        raise ValueError(f"indice {indice} : pas de levier retenu valable dans {FICHE_DES_INDICES.name} (lu : {levier!r})")
    return float(levier)


def compte_de(indice: str | None) -> dict:
    """Levier que les juges appliquent à une liste d'ordres, écrit tel quel dans leurs rapports : {"indice": nom du courtier ou
    None, "levier_max": x}. Sans indice : LEVIER_MAX, et `indice` vaut None pour que cela se voie (la porte peut le refuser).
    Un indice inconnu ou sans levier retenu lève ValueError."""
    if indice is None:
        return {"indice": None, "levier_max": float(LEVIER_MAX)}
    from labo import horaires
    try:
        return {"indice": horaires.nom_fusion(str(indice)), "levier_max": levier_du_compte(indice)}
    except KeyError as e:
        raise ValueError(str(e.args[0])) from None


def levier_de_taille(indice: str) -> float:
    """Plafond conseillé pour fixer les tailles sur cet indice : la même marge de sécurité que LEVIER_DE_TAILLE."""
    return LEVIER_DE_TAILLE / LEVIER_MAX * levier_du_compte(indice)


def plafonner_tailles(tr: pd.DataFrame, levier: float = LEVIER_DE_TAILLE) -> np.ndarray:
    """Taille de chaque ordre une fois ramenée à ce que le compte permet au moment où il s'ouvre : l'exposition ouverte ne
    dépasse jamais `levier` × (capital du matin moins les pertes nettes déjà encaissées ce jour-là). C'est ce que ferait
    un robot ; seuls des ordres déjà clôturés sont regardés. Pour les bancs, avant de présenter une liste au juge
    (table au format du juge) ; 0 : plus aucune place, l'ordre est à retirer.
    La marge entre LEVIER_DE_TAILLE et LEVIER_MAX couvre l'écart entre deux simulations de la même liste (moteur rapide,
    rejeu au tick) : jusqu'à 2,5 % du capital par jour."""
    te, ts = (_nombre(tr, c).astype(np.int64) for c in ("t_entree", "t_sortie"))
    demande, unitaire = _nombre(tr, "fraction"), _rendements_ordres(tr.assign(fraction=1.0))
    jour_e, jour_s = jour_de_seance(te), jour_de_seance(ts)
    prises = np.zeros(len(tr))
    ouverts: list[tuple[int, int]] = []                              # (sortie, ordre)
    ouvert, encaisse, jour = 0.0, 0.0, None
    for i in np.lexsort((ts, te)):
        if jour_e[i] != jour:
            jour, encaisse = jour_e[i], 0.0
        while ouverts and ouverts[0][0] <= te[i]:
            k = heapq.heappop(ouverts)[1]
            ouvert -= prises[k]
            encaisse += prises[k] * unitaire[k] if jour_s[k] == jour else 0.0
        place = levier * (1.0 + min(encaisse, 0.0)) - (ouvert if ouverts else 0.0)
        prises[i] = min(demande[i], max(place, 0.0))
        ouvert = prises[i] + (ouvert if ouverts else 0.0)
        heapq.heappush(ouverts, (int(ts[i]), int(i)))
    return prises


def _trades(tr: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Table des trades reconstruits par le juge (une ligne par trade) et refus éventuels."""
    te = _nombre(tr, "t_entree").astype(np.int64)
    ts = _nombre(tr, "t_sortie").astype(np.int64)
    ident = reconstruire_trades(te, ts, _nombre(tr, "sens"))
    raisons = []
    if "groupe" in tr.columns:
        eclates = pd.Series(ident).groupby(tr["groupe"].to_numpy(), sort=False, dropna=False).nunique()
        if int((eclates > 1).sum()):
            raisons.append(f"groupe déclaré sur des ordres qui ne se chevauchent pas : {int((eclates > 1).sum())} groupes "
                           f"(un trade ne réunit que des ordres de même sens ouverts en même temps ou qui se suivent aussitôt)")
    g = pd.DataFrame({"trade": ident, "r": _rendements_ordres(tr), "t_sortie": ts, "t_entree": te})
    tg = g.groupby("trade", sort=True).agg(r=("r", "sum"), t_sortie=("t_sortie", "max"), t_entree=("t_entree", "min"),
                                           n_ordres=("r", "size")).reset_index()
    tg["taille"] = taille_des_trades(ident, te, ts, _nombre(tr, "fraction"))
    if int(tg["n_ordres"].sum()) != len(tr):
        raisons.append("erreur de regroupement : des ordres ont disparu en formant les trades")
    tg["jour"] = jour_de_seance(tg["t_sortie"].to_numpy(np.int64))
    return tg, raisons


def _rejet(raisons: list[str], **plus) -> dict:
    return {"verdict": "REJET", "raisons": raisons, "score": None, **plus}


def calculer(tr: pd.DataFrame, periode, capital: float = CAPITAL_REFERENCE, controle_interdits: bool = True,
             detail: bool = False, levier_max: float = LEVIER_MAX, regard_controle: tuple | None = None,
             indice: str | None = None, spread_x: float = 1.0) -> dict:
    """Calcule le score et toutes les mesures.

    periode : ("AAAA-MM-JJ", "AAAA-MM-JJ") (fin exclue) ou liste de telles périodes : le juge construit lui-même la
    liste des journées de séance. Une liste d'identifiants de journées est acceptée si aucun jour ouvrable n'y manque.
    regard_controle : (étape, motif) si la période touche la zone de contrôle ; le regard est inscrit au registre.
    indice : écrit au registre avec ce regard ; il ne choisit PAS le levier (voir `levier_du_compte`, `levier_max`).
    spread_x : 1 à coût réel. Une liste dont les spreads ont été gonflés (frais durs) donne ici son facteur : les deux plafonds de
    vraisemblance du spread sont multipliés par lui, rien d'autre. De 1 à `interdits.SPREAD_X_MAX`. Le juge ne sait pas si la liste a
    vraiment été gonflée : à n'employer que sur une liste acceptée à coût réel, en vérifiant le gonflage (verdict_final.frais_durs)."""
    if not isinstance(tr, pd.DataFrame) or not tr.columns.is_unique:
        return _rejet(["liste d'ordres illisible (tableau attendu, sans colonne en double)"])
    refus_facteur = interdits.facteur_refuse(spread_x)
    if refus_facteur:
        return _rejet([refus_facteur])
    manquantes = [c for c in COLONNES if c not in tr.columns]
    if manquantes:
        return _rejet([f"colonnes manquantes : {manquantes}"])
    try:
        empreinte = empreinte_table(tr)
        jours, couverts = _lire_periode(periode)
    except (TypeError, ValueError, OverflowError) as e:
        return _rejet([str(e)])
    if not jours.shape[0]:
        return _rejet(["moins de deux journées de séance"])
    invalides = valider(tr)
    if invalides:
        return _rejet(invalides, n_ordres=int(len(tr)))
    te, ts = _nombre(tr, "t_entree"), _nombre(tr, "t_sortie")
    refus_zone = _garde_des_zones(jours, periode, te, ts, regard_controle, indice)
    if refus_zone:
        return _rejet(refus_zone, n_ordres=int(len(tr)))
    tr = _en_nombres(tr)
    r_ordres = _rendements_ordres(tr) if len(tr) else np.zeros(0)
    if not np.isfinite(r_ordres).all():
        return _rejet([f"rendement non fini sur {int((~np.isfinite(r_ordres)).sum())} ordres"], n_ordres=int(len(tr)))
    infractions = interdits.controler(tr, spread_x) if controle_interdits else []
    if infractions:
        return _rejet(infractions, n_ordres=int(len(tr)))
    if controle_interdits:
        repetes = int(tr.duplicated(subset=[c for c in COLONNES + FACULTATIVES if c in tr.columns]).sum())
        if repetes:
            return _rejet([f"ordres répétés : {repetes} lignes identiques à une autre (même instant, mêmes prix, même "
                           f"taille) ; un ordre plus gros s'écrit sur une seule ligne"], n_ordres=int(len(tr)))
    if len(tr):
        tg, refus = _trades(tr)
        if refus:
            return _rejet(refus, n_ordres=int(len(tr)))
        expo = exposition_max(te, ts, _nombre(tr, "fraction"))
        if expo > levier_max * (1 + 1e-9):
            return _rejet([f"exposition simultanée {expo:.1f} × le capital : au-dessus du levier du compte ({levier_max:g})"],
                          n_ordres=int(len(tr)))
        dehors = ~np.isin(jour_de_seance(ts.astype(np.int64)), couverts)
        if dehors.any():
            return _rejet([f"ordres hors de la période annoncée : {int(dehors.sum())} ordres"], n_ordres=int(len(tr)))
        expo_reelle = exposition_reelle_max(te, ts, _nombre(tr, "fraction"), r_ordres)
    else:
        tg = pd.DataFrame(columns=["trade", "r", "t_sortie", "t_entree", "n_ordres", "taille", "jour"])
        expo = expo_reelle = 0.0
    nt = int(len(tg))
    tous = np.union1d(jours, tg["jour"].to_numpy(np.int64)) if nt else jours
    nj = int(tous.shape[0])
    if nj < 2:
        return _rejet(["moins de deux journées de séance"])
    r = tg["r"].to_numpy(np.float64) if nt else np.zeros(0)
    gj = np.zeros(nj)
    if nt:
        somme = tg.groupby("jour")["r"].sum()
        gj[np.searchsorted(tous, somme.index.to_numpy(np.int64))] = somme.to_numpy()
    if not np.isfinite(gj).all():
        return _rejet(["gain du jour non fini"], n_ordres=int(len(tr)))
    # --- compte ruiné : perte de 100 % du capital du début de journée, en fin ou en cours de journée
    if nt:
        ordre = np.lexsort((tg["t_sortie"].to_numpy(np.int64), tg["jour"].to_numpy(np.int64)))
        js = tg["jour"].to_numpy(np.int64)[ordre]
        cumul = np.cumsum(r[ordre])
        debut = np.r_[True, js[1:] != js[:-1]]
        base = np.maximum.accumulate(np.where(debut, np.arange(js.shape[0]), 0))
        avant = np.where(base > 0, cumul[np.maximum(base - 1, 0)], 0.0)
        pire_en_cours = float((cumul - avant).min())
    else:
        pire_en_cours = 0.0
    if pire_en_cours <= -1.0 or (gj <= -1.0).any():
        return _rejet([f"compte ruiné : une journée perd {100 * -min(pire_en_cours, float(gj.min())):.0f} % du capital"],
                      n_ordres=int(len(tr)))
    if expo_reelle > levier_max * (1 + 1e-9):
        return _rejet([f"exposition simultanée {expo_reelle:.1f} × le capital restant après les pertes de la journée : "
                       f"au-dessus du levier du compte ({levier_max:g}) ; la taille doit suivre le capital restant "
                       f"(score.plafonner_tailles)"], n_ordres=int(len(tr)))
    # --- mesures
    gagnants = r > 0
    wr = float(gagnants.mean()) if nt else float("nan")
    g_moy = float(r[gagnants].mean()) if gagnants.any() else 0.0
    p_moy = float(-r[~gagnants].mean()) if (~gagnants).any() else 0.0
    moyenne = float(gj.mean())
    identite = (nt / nj) * (wr * g_moy - (1 - wr) * p_moy) if nt else 0.0
    cr = np.log1p(gj)                                         # croissance du capital réinvesti
    niveau = stats.niveau_prudent(nj)
    bb = stats.borne_basse(cr, niveau=niveau)
    bas, haut = stats.intervalle(cr)
    capital_cumule = np.exp(np.cumsum(cr))
    sommet = np.maximum.accumulate(np.concatenate([[1.0], capital_cumule]))[1:]
    dd = float((capital_cumule / sommet - 1.0).min())
    wr_eq = p_moy / (g_moy + p_moy) if (g_moy + p_moy) > 0 else float("nan")
    frac = _nombre(tr, "fraction") if len(tr) else np.zeros(0)
    frais_autres = float((frac * _nombre(tr, "frais_frac")).sum() / nt) if nt else 0.0
    frais_spread = float((frac * _nombre(tr, "cout_spread_frac")).sum() / nt) if ("cout_spread_frac" in tr.columns and nt) else float("nan")
    # trades de taille normale : les seuls comptés pour « le plus de trades gagnants par jour »
    if nt:
        taille = tg["taille"].to_numpy(np.float64)
        normal = taille >= TAILLE_NORMALE * taille_de_reference(taille)
        gagnants_jour = np.zeros(nj)
        np.add.at(gagnants_jour, np.searchsorted(tous, tg["jour"].to_numpy(np.int64)[gagnants & normal]), 1.0)
    else:
        normal = np.zeros(0, bool)
        gagnants_jour = np.zeros(nj)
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
    concluant = nj >= JOURS_MIN
    score = math.expm1(bb) * PB
    res = {
        "verdict": "OK" if concluant else "TROP_COURT",
        "score": score if concluant else None,                # pb du capital par jour, capital réinvesti, estimation prudente
        "unite_score": "points de base du capital par jour, capital réinvesti (borne basse " + f"{100 * niveau:g}".replace(".", ",") + " %)",
        "niveau_borne": niveau,
        "croissance_jour_pb": math.expm1(float(cr.mean())) * PB,
        "croissance_jour_ic90_pb": [math.expm1(bas) * PB, math.expm1(haut) * PB],
        "gain_jour_moyen_pb": moyenne * PB,
        "identite_formule_pb": identite * PB,
        "n_jours": nj,
        "n_trades": nt,
        "n_ordres": int(len(tr)),
        "trades_par_jour": nt / nj,
        "trades_normaux_par_jour": float(normal.sum()) / nj,
        "gagnants_par_jour": float(gagnants_jour.sum()) / nj,
        "gagnants_tous_par_jour": float(gagnants.sum()) / nj,
        "win_rate": wr,
        "gain_moyen_pb": g_moy * PB,
        "perte_moyenne_pb": p_moy * PB,
        "win_rate_equilibre": wr_eq,
        "ecart_win_rate": (wr - wr_eq) if nt else float("nan"),
        "frais_spread_par_trade_pb": frais_spread * PB if np.isfinite(frais_spread) else None,
        "frais_autres_par_trade_pb": frais_autres * PB,
        "part_journees_gagnantes": float((gj > 0).mean()),
        "part_journees_perdantes": float((gj < 0).mean()),
        "part_journees_sans_trade": float(1.0 - np.isin(tous, tg["jour"].to_numpy(np.int64)).mean()) if nt else 1.0,
        "sharpe_jour": stats.sharpe(cr),
        "sharpe_annuel": stats.sharpe(cr) * np.sqrt(252.0) if nj > 2 else float("nan"),
        "perte_max": dd,
        "pire_jour_pb": float(gj.min()) * PB,
        "pire_moment_d_une_journee_pb": pire_en_cours * PB,
        "meilleur_jour_pb": float(gj.max()) * PB,
        "exposition_max": expo,
        "exposition_reelle_max": expo_reelle,
        "levier_max": float(levier_max),
        "gain_jour_sans_1pct_meilleurs_trades_pb": sans_top1_trades * PB,
        "gain_jour_sans_5pct_meilleurs_trades_pb": sans_top_trades * PB,
        "gain_jour_sans_5pct_meilleurs_jours_pb": sans_top_jours * PB,
        "p_croissance_nulle": stats.p_moyenne_positive(cr),
        "capital_reference": capital,
        "gain_jour_moyen_usd": moyenne * capital,
        "gain_jour_prudent_usd": math.expm1(bb) * capital,
        "premier_jour": date_iso(tous[0]),
        "dernier_jour": date_iso(tous[-1]),
        "controle_interdits": bool(controle_interdits),
        "empreinte_table": empreinte,
    }
    if not concluant:
        res["score_indicatif"] = score
        res["raisons"] = [f"trop court pour conclure : {nj} journées (minimum {JOURS_MIN})"]
    if detail:
        res["_jours"] = tous
        res["_gains"] = gj
        res["_croissances"] = cr
        res["_gagnants_jour"] = gagnants_jour
        res["_trades"] = tg
    return res


def lire_table(chemin: str | Path) -> pd.DataFrame:
    chemin = Path(chemin)
    if chemin.suffix == ".parquet":
        return pd.read_parquet(chemin)
    return pd.read_csv(chemin)


def lire_periode(debut: str | None, fin: str | None, fichier: str | None):
    """Période d'une commande : --periode début fin, ou --periodes fichier.json ([["début", "fin"], ...])."""
    if fichier:
        return [tuple(x) for x in json.loads(Path(fichier).read_text(encoding="utf-8"))]
    if debut and fin:
        return (debut, fin)
    raise SystemExit("donner --periode DÉBUT FIN ou --periodes fichier.json")


def main() -> int:
    from outils import empreintes
    p = argparse.ArgumentParser(description="Score ScalpIA d'une liste d'ordres")
    p.add_argument("ordres", help="fichier .parquet ou .csv des ordres exécutés")
    p.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=(None, None), help="période testée (fin exclue)")
    p.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    p.add_argument("--etape", type=int, required=True, help="étape du projet : l'essai est compté automatiquement")
    p.add_argument("--indice", default=None, help="indice de la liste (NAS100, USTEC, HK50...) : le levier du juge est celui de cet indice")
    p.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    p.add_argument("--sortie", default=None)
    a = p.parse_args()
    try:
        essais.lire()                                # un essai qui ne pourrait pas être compté n'est pas fait
        levier = LEVIER_MAX if a.indice is None else levier_du_compte(a.indice)
        tr = lire_table(a.ordres)
        periode = lire_periode(a.periode[0], a.periode[1], a.periodes)
        try:
            empreinte = empreinte_table(tr)
        except ValueError:                           # table illisible : refusée, mais comptée
            empreinte = None
        etape, _ = essais.etape_du_tour(a.etape, candidat=empreinte)        # l'étape du tour ouvert, pas le numéro donné
    except (KeyError, OSError, ValueError) as e:
        print("REFUS :", e.args[0] if isinstance(e, KeyError) else e)
        return 4
    res = calculer(tr, periode, levier_max=levier, indice=a.indice, regard_controle=(etape, a.regard_controle) if a.regard_controle else None)
    res.update({"juge": "outils/score.py", "etape": etape, "indice": a.indice, "levier_max": levier, "empreinte_table": empreinte,
                "empreinte_juges": empreintes.empreinte_globale()})
    essais.noter(etape, "outils/score.py " + str(a.ordres), 1, sharpes=res.get("sharpe_jour"), jours=res.get("n_jours"),
                 empreinte=empreinte, genre="score")
    txt = json.dumps(res, indent=1, ensure_ascii=False, default=float)
    if a.sortie:
        Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
        Path(a.sortie).write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if res["verdict"] == "OK" else 2


if __name__ == "__main__":
    sys.exit(main())
