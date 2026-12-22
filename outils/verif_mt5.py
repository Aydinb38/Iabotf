#!/usr/bin/env python3
"""Vérification du moteur exact au tick (labo/moteur_ticks.py) contre MetaTrader 5, ordre par ordre.

Ce que fait ce script :
  1. il compile outils/mt5/VerifMoteur.mq5 avec le vrai MetaEditor (outils/mt5/compiler.sh) ;
  2. pour chaque essai, il prépare des ticks (temps en millisecondes, prix milieu, demi-spread) et des ordres
     tirés au hasard (graine fixe), les fait simuler par le moteur Python (labo.moteur_ticks.simuler_ticks),
     écrit les mêmes ticks et les mêmes ordres dans deux fichiers binaires, lance le testeur de MetaTrader 5
     en mode « calculs mathématiques » (outils/mt5/tester.sh --modele 3) et relit le CSV écrit par l'EA ;
  3. il compare les deux résultats ordre par ordre : état identique, instants identiques, prix identiques
     à 1e-9 près (il compte aussi les ordres identiques au bit près) ; il vérifie que l'EA a servi les mêmes
     constantes que le moteur (marge EPS des touches exactes, borne de l'instant limite) ;
  4. contre-épreuve : il change une règle à la fois dans une copie en mémoire du moteur Python (jamais dans le
     fichier) et vérifie que la comparaison avec le résultat de MT5 voit alors des différences ; une règle
     changée que personne ne voit serait une règle que les essais ne vérifient pas ;
  5. il écrit rapports/etape1/verif_mt5_rejeu.json. Code retour 0 seulement si TOUS les ordres de TOUS les
     essais sont identiques ET si toutes les règles changées sont vues (1 = écarts ou règle non vue,
     2 = un essai n'a pas pu tourner) ;
  6. essai COMPLET seulement (sans argument) : il tente de lancer la simulation d'ordres OFFICIELLE du testeur
     (modes 0, 1, 2 et 4) avec un EA d'essai sur un symbole personnalisé à ticks artificiels, garde le journal
     de chaque tentative dans rapports/etape1/mt5_tentatives/, et écrit la pièce lue par la porte 1 :
     rapports/etape1/verif_mt5.json (statut, raison, tentatives, rejeu MQL5).

Quatre familles d'essais :
  verif_moteur  ticks réels et ordres de outils/verif_moteur.py : c'est sa fonction de tirage qui est appelée
                (`tirer_ordres`), avec le marché du laboratoire (demi-spread selon l'heure et l'agitation, objectifs
                et stops de 2 à 40 spreads, durées de 2 minutes à 1 heure, instant limite du laboratoire) ;
  couverture    mêmes ticks réels mais avec le demi-spread du modèle de coûts (heure et agitation, scénario « base ») et des
                ordres choisis pour passer par toutes les règles : distance minimale, instant limite (y compris
                la plus grande valeur possible, que le moteur borne), minutes sans tick, ordres avant le premier
                tick et jusqu'au dernier, ordres en double, fichier non trié ;
  artificiel    ticks fabriqués sur une grille BINAIRE (heures multiples de 250 ms, prix multiples de 0,125 point)
                pour que les cas d'égalité exacte arrivent souvent : tick à l'heure exacte d'une échéance, stop
                touché exactement, objectif touché sans être dépassé ;
  decimal       ticks fabriqués sur une grille DÉCIMALE (bid et ask à 0,05 point près, des nombres qui ne tombent
                pas juste en binaire) : les touches exactes sont fréquentes et les arrondis des nombres à virgule
                tombent tantôt d'un côté du niveau, tantôt de l'autre. C'est l'essai de la marge EPS.

ATTENTION : ce n'est PAS la simulation d'ordres officielle de MT5 qui est vérifiée (elle refuse de démarrer
sans compte). C'est une seconde écriture des règles, en MQL5, exécutée par le testeur MT5.

Usage :
  python outils/verif_mt5.py                    # essai complet : USTEC 2025-04, US500 2024-08, DE30 2025-10, artificiel, decimal
  python outils/verif_mt5.py USTEC 2025-04      # un seul symbole et un seul mois (zone de recherche : avant 2025-12)
Options : --n 12000  --latences 250,0,1000  --familles verif_moteur,couverture,artificiel,decimal
          --sortie fichier.json  --travail dossier  --garder-fichiers  --sans-contre-epreuves
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import couts, marche, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402
from outils import scelle  # noqa: E402
from outils import verif_moteur  # noqa: E402  (le tirage « verif_moteur » est le sien)
from outils.verif_moteur import DUREES, MULTIPLES  # noqa: E402  (mêmes familles d'objectifs, de stops et de durées)

ESSAIS_PAR_DEFAUT = [("USTEC", "2025-04"), ("US500", "2024-08"), ("DE30", "2025-10")]
GRAINE = verif_moteur.GRAINE
TOLERANCE_PRIX = 1e-9
SANS_LIMITE = int(moteur_ticks.SANS_LIMITE)         # « pas d'instant limite » : la valeur par défaut de simuler_ticks
LIMITE_MAX = int(np.iinfo(np.int64).max)            # la plus grande valeur qu'un ordre peut porter : le moteur la borne
LATENCES_PAR_DEFAUT = "250,0,1000"
FAMILLES_PAR_DEFAUT = "verif_moteur,couverture,artificiel,decimal"
N_PAR_DEFAUT = 12000
SORTIE_PAR_DEFAUT = RACINE / "rapports" / "etape1" / "verif_mt5_rejeu.json"
PIECE_DE_LA_PORTE = RACINE / "rapports" / "etape1" / "verif_mt5.json"
DOSSIER_TENTATIVES = RACINE / "rapports" / "etape1" / "mt5_tentatives"
CHAMPS = ("etat", "t_entree_ms", "prix_entree", "t_sortie_ms", "prix_sortie", "prix_ref")

# formats des deux fichiers binaires lus par l'EA (entiers et doubles de 64 bits, petit-boutistes)
TYPE_TICK = np.dtype([("ms", "<i8"), ("milieu", "<f8"), ("demi", "<f8")])                      # 24 octets
TYPE_ORDRE = np.dtype([("minute", "<i8"), ("sens", "<i8"), ("objectif", "<f8"), ("stop", "<f8"),
                       ("duree_max", "<i8"), ("limite", "<i8")])                               # 48 octets

OUTILS_MT5 = RACINE / "outils" / "mt5"
SOURCE_EA = OUTILS_MT5 / "VerifMoteur.mq5"
MT5_RACINE = Path(os.environ.get("MT5_RACINE", "/opt/mt5_scalpia"))
MT5_TERMINAL = MT5_RACINE / "prefix" / "drive_c" / "MT5"


def mt5_commun() -> Path:
    """Dossier commun du terminal, que lit l'EA. Calculé à l'usage, jamais à l'import : demander le nom de l'utilisateur ouvre un
    fichier du système, et le juge de causalité ferme toute ouverture de fichier pendant qu'il importe le module d'un générateur
    (celui des pièges importe tous les juges, dont celui-ci)."""
    return (MT5_RACINE / "prefix" / "drive_c" / "users" / pwd.getpwuid(os.getuid()).pw_name / "AppData" / "Roaming"
            / "MetaQuotes" / "Terminal" / "Common" / "Files" / "scalpia")


# famille « artificiel »
T0_ARTIFICIEL = 1_000_000_020_000        # 9 septembre 2001 à 01:47:00 UTC : une minute ronde, loin des données du projet
PAS_MS = np.array([0, 250, 500, 750, 1000, 2000, 5000, 30000, 59000, 60000, 61000, 180000])
PROBA_PAS = np.array([.15, .35, .15, .05, .15, .05, .04, .03, .01, .01, .005, .005])
SAUTS = np.array([-3, -2, -1, 0, 1, 2, 3])
PROBA_SAUTS = np.array([.02, .08, .25, .30, .25, .08, .02])
DISTANCES_ARTIFICIEL = np.array([0.125, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0, 10.0])
DUREES_ARTIFICIEL = np.array([0, 1, 2, 5, 30, 60, 120, 600])
# (latence en ms, distance minimale) des essais artificiels ; la latence 250 est aussi essayée sans distance minimale
ESSAIS_ARTIFICIELS_EN_PLUS = [(250, 0.0)]
DIST_MIN_ARTIFICIEL = 0.25

# famille « decimal » : prix sur une grille décimale, qui ne tombent pas juste en binaire
T0_DECIMAL = 1_100_000_040_000           # 9 novembre 2004 à 11:34:00 UTC : une minute ronde, loin des données du projet
DISTANCES_DECIMALES = np.array([0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0, 5.0])
ESSAIS_DECIMAUX = [(250, 0.3), (0, 0.3), (1000, 0.0)]         # (latence en ms, distance minimale)

# simulation d'ordres officielle du testeur : les modes que le testeur refuse de lancer sans compte
MODELES_OFFICIELS = {0: "chaque tick", 1: "OHLC 1 minute", 2: "prix d'ouverture", 4: "chaque tick sur ticks réels"}
REFUS_SANS_COMPTE = "tester not started because the account is not specified"
EA_D_ESSAI = OUTILS_MT5 / "essai" / "EssaiMinimal.mq5"
SYMBOLE_D_ESSAI = "ESSAI_SC"             # symbole personnalisé à ticks ARTIFICIELS (outils/mt5/essai/exemple_complet.sh)


# Contre-épreuves : (nom, ce qui change, [(texte de labo/moteur_ticks.py, texte mis à la place, nombre d'endroits)]).
_DANS_LE_DELAI = "\n" + " " * 24        # les tests de stop et d'objectif faits pendant le délai de la sortie au temps
_REFUS_ACHAT = "if cote >= niv_tp - dist_min - EPS or cote <= niv_sl + dist_min + EPS:"
_REFUS_VENTE = "if cote <= niv_tp + dist_min + EPS or cote >= niv_sl - dist_min - EPS:"
REGLES_CHANGEES = [
    ("objectif_des_qu_il_est_touche", "l'objectif sort dès qu'il est touché, sans être dépassé",
     [("if c2 > niv_tp + EPS:", "if c2 >= niv_tp - EPS:", 2), ("if c2 < niv_tp - EPS:", "if c2 <= niv_tp + EPS:", 2)]),
    ("objectif_execute_au_prix_du_tick", "l'objectif est exécuté au prix du tick au lieu de son propre prix",
     [("p_s[k] = niv_tp", "p_s[k] = c2", 4)]),
    ("stop_seulement_s_il_est_depasse", "le stop ne sort que s'il est dépassé, pas s'il est seulement touché",
     [("if c2 <= niv_sl + EPS:", "if c2 < niv_sl - EPS:", 2), ("if c2 >= niv_sl - EPS:", "if c2 > niv_sl + EPS:", 2)]),
    ("stop_execute_au_prix_du_stop", "le stop est exécuté à son propre prix au lieu du prix du tick",
     [("p_s[k] = c2", "p_s[k] = niv_sl", 4)]),
    ("marge_de_touche_supprimee", "la marge de 1e-9 point des touches exactes est supprimée : les arrondis décident",
     [("EPS = 1e-9 ", "EPS = 0.0  ", 1)]),
    ("decision_tick_a_l_heure_pile_ignore", "un tick à l'heure exacte du début de la minute ne compte pas",
     [("if t[c] < td:", "if t[c] <= td:", 1)]),
    ("minute_de_60_secondes_incluses", "un premier tick exactement 60 secondes après le début est accepté",
     [("t[i0] >= td + 60000", "t[i0] > td + 60000", 1)]),
    ("niveaux_depuis_le_prix_d_execution", "objectif et stop comptés depuis le prix d'exécution, pas depuis le prix de référence",
     [("        px = mid[ie] + s * demi[ie]\n", "        px = mid[ie] + s * demi[ie]\n        ref = px\n"
       "        niv_tp = ref + s * tp[k]\n        niv_sl = ref - s * sl[k]\n", 1)]),
    ("entree_sans_latence", "l'ordre d'entrée est exécuté à la cotation du tick de décision",
     [("cible = t[i0] + latence_ms", "cible = t[i0]", 1)]),
    ("entree_tick_a_l_heure_d_arrivee_ignore", "un tick à l'heure exacte d'arrivée de l'ordre d'entrée ne compte pas",
     [("t[ie + 1] <= cible:", "t[ie + 1] < cible:", 1)]),
    ("heure_d_entree_celle_du_tick", "l'heure d'entrée notée est celle du tick et non l'heure d'arrivée de l'ordre",
     [("t_e[k] = cible", "t_e[k] = t[ie]", 1)]),
    ("jamais_de_refus_a_l_execution", "l'ordre est exécuté même si l'objectif ou le stop est déjà atteint",
     [(_REFUS_ACHAT, "if False:", 1), (_REFUS_VENTE, "if False:", 1)]),
    ("refus_seulement_si_depasse", "le refus à l'exécution demande un niveau dépassé, pas seulement touché",
     [(_REFUS_ACHAT, "if cote > niv_tp - dist_min + EPS or cote < niv_sl + dist_min - EPS:", 1),
      (_REFUS_VENTE, "if cote < niv_tp + dist_min - EPS or cote > niv_sl - dist_min + EPS:", 1)]),
    ("refus_sans_distance_minimale", "le refus à l'exécution oublie la distance minimale",
     [(_REFUS_ACHAT, "if cote >= niv_tp - EPS or cote <= niv_sl + EPS:", 1),
      (_REFUS_VENTE, "if cote <= niv_tp + EPS or cote >= niv_sl - EPS:", 1)]),
    ("distance_egale_au_minimum_refusee", "une distance égale à la distance minimale est refusée",
     [("tp[k] < dist_min or sl[k] < dist_min", "tp[k] <= dist_min or sl[k] <= dist_min", 1)]),
    ("duree_depuis_le_tick_de_decision", "la durée maximale est comptée depuis le tick de décision, pas depuis le début de la minute",
     [("td + duree_max[k] * 1000", "t[i0] + duree_max[k] * 1000", 2)]),
    ("egalite_duree_et_limite", "si la durée maximale et l'instant limite tombent au même instant, c'est la durée qui est notée",
     [("td + duree_max[k] * 1000 < t_fin", "td + duree_max[k] * 1000 <= t_fin", 1)]),
    ("instant_limite_sans_borne", "l'instant limite n'est plus borné : la plus grande valeur déborde une fois en millisecondes",
     [("np.minimum(heures_limites(ordres, n, sans_limite, SANS_LIMITE), SANS_LIMITE)", "heures_limites(ordres, n, sans_limite, SANS_LIMITE)", 1)]),
    ("sortie_tick_a_l_heure_de_l_echeance_ignore", "un tick à l'heure exacte de l'échéance ne décide pas la sortie",
     [("if t[j] >= t_fin:", "if t[j] > t_fin:", 1)]),
    ("sortie_sans_latence", "la sortie au temps est exécutée à la cotation du tick où elle est décidée",
     [("cible_s = t[j] + latence_ms", "cible_s = t[j]", 1)]),
    ("sortie_tick_a_l_heure_d_arrivee_ignore", "un tick à l'heure exacte d'arrivée de l'ordre de sortie ne compte pas",
     [("t[jj + 1] <= cible_s:", "t[jj + 1] < cible_s:", 1)]),
    ("heure_de_sortie_celle_du_tick", "l'heure de sortie au temps notée est celle du tick et non l'heure d'arrivée de l'ordre",
     [("t_s[k] = cible_s", "t_s[k] = t[jj]", 1)]),
    ("stop_inactif_pendant_le_delai_de_sortie", "le stop n'est plus surveillé entre la décision de sortie et son exécution",
     [(_DANS_LE_DELAI + "if c2 <= niv_sl + EPS:", _DANS_LE_DELAI + "if False:", 1),
      (_DANS_LE_DELAI + "if c2 >= niv_sl - EPS:", _DANS_LE_DELAI + "if False:", 1)]),
    ("objectif_inactif_pendant_le_delai_de_sortie", "l'objectif n'est plus surveillé entre la décision de sortie et son exécution",
     [(_DANS_LE_DELAI + "if c2 > niv_tp + EPS:", _DANS_LE_DELAI + "if False:", 1),
      (_DANS_LE_DELAI + "if c2 < niv_tp - EPS:", _DANS_LE_DELAI + "if False:", 1)]),
    ("fin_des_donnees_au_prix_milieu", "la position encore ouverte au dernier tick est fermée au prix milieu",
     [("p_s[k] = mid[m - 1] - s * demi[m - 1]", "p_s[k] = mid[m - 1]", 1)]),
    ("fin_des_donnees_sortie_datee_avant_l_entree", "à la fin des données la sortie est datée du dernier tick, même s'il précède l'entrée",
     [("t_s[k] = t[m - 1] if t[m - 1] > t_e[k] else t_e[k]", "t_s[k] = t[m - 1]", 1)]),
]


class Echec(Exception):
    """Un essai n'a pas pu tourner (compilation, testeur, fichier absent...)."""


def moteurs_modifies() -> list:
    """Copies en mémoire de labo/moteur_ticks.py avec UNE règle changée chacune (le fichier n'est pas touché).
    Rend une liste de (nom, ce qui change, fonction simuler_ticks modifiée)."""
    source = (RACINE / "labo" / "moteur_ticks.py").read_text(encoding="utf-8").replace("@njit(cache=True)", "@njit")
    res = []
    for nom, quoi, remplacements in REGLES_CHANGEES:
        texte = source
        for ancien, nouveau, nb in remplacements:
            if texte.count(ancien) != nb:
                raise Echec(f"contre-épreuve {nom} : « {ancien.strip()} » trouvé {texte.count(ancien)} fois dans "
                            f"labo/moteur_ticks.py au lieu de {nb} (le moteur a changé ?)")
            texte = texte.replace(ancien, nouveau)
        espace: dict = {}
        exec(compile(texte, f"<moteur_ticks modifié : {nom}>", "exec"), espace)
        res.append((nom, quoi, espace["simuler_ticks"]))
    return res


# ----------------------------------------------------------------------------------------------------------------
# ticks
# ----------------------------------------------------------------------------------------------------------------
def _bornes_du_mois(mois: str):
    """(année, mois, premier jour du mois, premier jour du mois suivant) ; les deux jours en dates ISO."""
    y, m = (int(x) for x in mois.split("-"))
    return y, m, f"{y:04d}-{m:02d}-01", f"{y + (m == 12):04d}-{m % 12 + 1:02d}-01"


def lire_ticks(sym: str, mois: str):
    """Ticks réels d'un mois, préparés comme outils/verif_moteur.py. Rend (t_ms, prix milieu, renseignements).

    Même lecture (labo.donnees.acces.lire_ticks, qui passe par le gardien du scellé) et même filtre que
    outils/verif_moteur.py. Une différence voulue : si le fichier contient des ticks qui ne sont pas dans l'ordre du
    temps, ils sont d'abord remis dans l'ordre (tri stable), comme le fait labo/donnees/convertir.py pour construire
    la couche S1. Le moteur exact et l'EA demandent tous les deux des ticks dans l'ordre du temps."""
    y, m, _, fin = _bornes_du_mois(mois)
    if acces._s(fin) > scelle.debut_controle():
        raise SystemExit(f"{sym} {mois} refusé : ce script ne lit que la zone de recherche (mois avant 2025-12).")
    t, bid, ask, _ = acces.lire_ticks(sym, y, m, "verif_mt5")
    lus = int(t.shape[0])
    reculs = int((np.diff(t) < 0).sum())
    if reculs:
        ordre = np.argsort(t, kind="stable")
        t, bid, ask = t[ordre], bid[ordre], ask[ordre]
    g, *_ = _filtrer(t, bid, ask, 0.003)
    t, bid, ask = t[g], bid[g], ask[g]
    if t.shape[0] == 0:
        raise SystemExit(f"{sym} {mois} : aucun tick.")
    return t, 0.5 * (bid + ask), {"ticks_lus": lus, "ticks_gardes": int(t.shape[0]),
                                  "reculs_du_temps_dans_le_fichier": reculs}


def memes_secondes_que_s1(sym: str, mois: str, sec: np.ndarray):
    """Les secondes qui ont un tick sont-elles celles de la couche S1 du projet ? outils/verif_moteur.py tire ses
    minutes dans la couche S1 : si les secondes sont les mêmes, les ordres tirés ici sont les mêmes que les siens.
    Rend True, False, ou None si la couche S1 de ce mois n'existe pas."""
    _, _, debut, fin = _bornes_du_mois(mois)
    try:
        s1 = acces.charger_s1(sym, debut, fin, "verif_mt5")["sec"]
    except (OSError, KeyError, ValueError):
        return None
    if s1.shape[0] == 0:
        return None
    return bool(s1.shape[0] == sec.shape[0] and (s1 == sec).all())


def marche_du_mois(sym: str, mois: str) -> dict:
    """Marché du laboratoire pour ce mois (scénario « base »), celui de outils/verif_moteur.py."""
    _, _, debut, fin = _bornes_du_mois(mois)
    return marche.charger(sym, debut, fin, scenario="base", motif="verif_mt5")


def demi_spread_du_laboratoire(m: dict, t: np.ndarray) -> np.ndarray:
    """Demi-spread du compte visé à chaque tick : celui de sa seconde dans le marché du laboratoire `m` (heure de la
    journée et agitation du moment), comme le fait outils/verif_moteur.py."""
    sec_t = t // 1000
    idx = np.minimum(np.searchsorted(m["sec"], sec_t), m["sec"].shape[0] - 1)
    exact = m["sec"][idx] == sec_t
    idx[~exact] = np.maximum(idx[~exact] - 1, 0)
    return np.ascontiguousarray(m["demi"][idx], dtype=np.float64)


def ticks_artificiels(rng, n: int):
    """Ticks fabriqués : heures sur une grille de 250 ms (un tick sur vingt décalé de quelques ms), beaucoup de
    ticks à la même milliseconde, des trous de 30 s à 3 minutes, prix milieu sur une grille de 0,25 point."""
    pas = rng.choice(PAS_MS, p=PROBA_PAS, size=n)
    pas[0] = 0
    t = T0_ARTIFICIEL + np.cumsum(pas)
    decale = rng.random(n) < 0.05
    t = np.sort(t + np.where(decale, rng.integers(1, 10, size=n), 0), kind="stable")
    t[-1] = (t[-1] // 1000 + 1) * 1000             # le dernier tick tombe sur une seconde ronde (ordres en route à la fin)
    mid = 10000.0 + 0.25 * np.cumsum(rng.choice(SAUTS, p=PROBA_SAUTS, size=n))
    bloc = (t // 600_000) % 5                      # le demi-spread change toutes les 10 minutes
    demi = np.select([bloc == 0, bloc == 1], [0.5, 0.125], 0.25)
    return t.astype(np.int64), mid, demi


def ticks_decimaux(rng, n: int):
    """Ticks fabriqués sur une grille DÉCIMALE : bid et ask à 0,05 point près (spread de 0,10, 0,20 ou 0,30 point),
    des nombres qui ne tombent pas juste en binaire. Mêmes heures que les ticks artificiels (grille de 250 ms, ticks
    à la même milliseconde, trous). Les touches exactes d'un stop ou d'un objectif sont fréquentes, et les arrondis
    des nombres à virgule (milieu ± demi-spread, niveau = référence ± distance) tombent tantôt d'un côté du niveau,
    tantôt de l'autre : avec la marge EPS du moteur les deux écritures décident pareil ; sans elle, ce sont les
    arrondis qui décident (contre-épreuve « marge_de_touche_supprimee »)."""
    pas = rng.choice(PAS_MS, p=PROBA_PAS, size=n)
    pas[0] = 0
    t = T0_DECIMAL + np.cumsum(pas)
    decale = rng.random(n) < 0.05
    t = np.sort(t + np.where(decale, rng.integers(1, 10, size=n), 0), kind="stable")
    t[-1] = (t[-1] // 1000 + 1) * 1000             # le dernier tick tombe sur une seconde ronde (ordres en route à la fin)
    dixiemes = 200_000 + np.cumsum(rng.choice(SAUTS, p=PROBA_SAUTS, size=n))       # prix milieu en dixièmes de point
    bloc = (t // 600_000) % 5                      # le spread change toutes les 10 minutes
    spread = np.select([bloc == 0, bloc == 1], [30, 10], 20)                       # en centièmes de point
    bid = (10 * dixiemes - spread // 2) / 100.0    # le nombre à virgule le plus proche du prix décimal
    ask = (10 * dixiemes + spread // 2) / 100.0
    return t.astype(np.int64), 0.5 * (bid + ask), 0.5 * (ask - bid)


# ----------------------------------------------------------------------------------------------------------------
# ordres
# ----------------------------------------------------------------------------------------------------------------
def ordres_verif_moteur(m: dict, sym: str, n: int) -> dict:
    """Les ordres de outils/verif_moteur.py : c'est sa propre fonction de tirage qui est appelée."""
    return verif_moteur.tirer_ordres(m, sym, n)["ordres"]


def _limites(rng, t_dec: np.ndarray, duree: np.ndarray) -> np.ndarray:
    """Instant limite : 35 % sans limite (dont 10 % avec la plus grande valeur possible, que le moteur doit borner
    pour ne pas déborder en millisecondes), 25 % égal à la fin de la durée maximale, 40 % au hasard autour."""
    n = t_dec.shape[0]
    u = rng.random(n)
    autour = t_dec + rng.integers(-300, 5400, size=n)
    sans = np.where(u < 0.10, LIMITE_MAX, SANS_LIMITE)
    return np.where(u < 0.35, sans, np.where(u < 0.60, t_dec + duree, autour)).astype(np.int64)


def ordres_aux_bords(rng, t: np.ndarray, distances: np.ndarray, nb_max: int) -> dict:
    """Ordres placés exprès aux bords : juste avant et juste après la limite de 60 secondes d'une minute sans tick,
    autour du premier tick, dans les dernières secondes des données, après le dernier tick."""
    debut, fin = int(t[0] // 1000), int(t[-1] // 1000)
    grand = float(distances.max())
    lignes = []                                    # (t_dec, sens, tp, sl, durée, limite)
    # 1) trous de 60 secondes ou plus : la seconde s0 est la dernière dont la minute finit avant le tick d'après
    apres = np.where(np.diff(t) >= 60000)[0] + 1
    if apres.shape[0]:
        for i in rng.choice(apres, size=min(150, apres.shape[0]), replace=False):
            s0 = int((t[i] - 60000) // 1000)
            for s in (s0, s0 + 1):
                lignes.append((s, int(rng.choice([-1, 1])), float(rng.choice(distances)), float(rng.choice(distances)),
                               600, SANS_LIMITE))
    # 2) fin des données : ordre d'entrée en route ou position ouverte au dernier tick
    for j in range(6):
        for sens in (-1, 1):
            lignes.append((fin - j, sens, grand, grand, 3600, SANS_LIMITE))
    # 3) fin des données : ordre de sortie en route au dernier tick (l'instant limite tombe dans les dernières secondes)
    for j in range(6):
        for sens in (-1, 1):
            lignes.append((fin - 300 - j, sens, grand, grand, 0, fin - j % 3))
    # 4) début des données et après la fin
    for s in (debut - 61, debut - 60, debut - 59, debut - 1, debut, fin + 1, fin + 61):
        for sens in (-1, 1):
            lignes.append((s, sens, grand, grand, 600, SANS_LIMITE))
    if len(lignes) > nb_max:
        lignes = [lignes[i] for i in sorted(rng.choice(len(lignes), size=nb_max, replace=False))]
    a = np.array(lignes, dtype=object).reshape(-1, 6)
    return {"t_dec": a[:, 0].astype(np.int64), "sens": a[:, 1].astype(np.int64), "tp": a[:, 2].astype(np.float64),
            "sl": a[:, 3].astype(np.float64), "duree_max": a[:, 4].astype(np.int64), "t_limite": a[:, 5].astype(np.int64)}


def _melanger(rng, *groupes: dict) -> dict:
    """Met plusieurs groupes d'ordres bout à bout et les mélange : le fichier n'est pas dans l'ordre du temps."""
    o = {k: np.concatenate([g[k] for g in groupes]) for k in groupes[0]}
    ordre = rng.permutation(o["t_dec"].shape[0])
    return {k: v[ordre] for k, v in o.items()}


def ordres_couverture(rng, t: np.ndarray, sec: np.ndarray, n: int, spread: float) -> dict:
    """Ordres sur ticks réels choisis pour passer par toutes les règles du moteur."""
    multiples = np.concatenate([[0.5, 1.0], MULTIPLES])
    durees = np.concatenate([[0, 20], DUREES])
    bords = ordres_aux_bords(rng, t, multiples * spread, n // 4)
    n -= bords["t_dec"].shape[0]
    debut, fin = int(t[0] // 1000), int(t[-1] // 1000)
    minutes = np.unique(sec // 60) * 60
    n1, n2, n3 = int(0.55 * n), int(0.25 * n), int(0.10 * n)
    a = rng.choice(minutes, size=n1)                        # minutes cotées, sans rien écarter (trous et bords compris)
    b = rng.integers(debut - 180, fin + 180, size=n2)       # secondes quelconques : week-ends, trous, hors des données
    c = fin - rng.integers(0, 5400, size=n3)                # dernière heure et demie : positions ouvertes à la fin
    d = rng.choice(np.concatenate([a, b, c]), size=n - n1 - n2 - n3)   # doublons : plusieurs ordres au même instant
    t_dec = np.concatenate([a, b, c, d]).astype(np.int64)
    n = t_dec.shape[0]
    duree = rng.choice(durees, size=n).astype(np.int64)
    hasard = {"t_dec": t_dec, "sens": rng.choice([-1, 1], size=n).astype(np.int64),
              "tp": rng.choice(multiples, size=n) * spread, "sl": rng.choice(multiples, size=n) * spread,
              "duree_max": duree, "t_limite": _limites(rng, t_dec, duree)}
    return _melanger(rng, hasard, bords)


def ordres_artificiels(rng, t: np.ndarray, n: int, distances: np.ndarray = DISTANCES_ARTIFICIEL) -> dict:
    """Ordres sur ticks artificiels : minutes rondes ou secondes quelconques, distances sur la grille des prix."""
    bords = ordres_aux_bords(rng, t, distances, n // 4)
    n -= bords["t_dec"].shape[0]
    debut, fin = int(t[0] // 1000), int(t[-1] // 1000)
    n1 = int(0.6 * n)
    a = (debut // 60 + rng.integers(-2, (fin - debut) // 60 + 3, size=n1)) * 60
    b = rng.integers(debut - 120, fin + 120, size=n - n1)
    t_dec = np.concatenate([a, b]).astype(np.int64)
    duree = rng.choice(DUREES_ARTIFICIEL, size=n).astype(np.int64)
    hasard = {"t_dec": t_dec, "sens": rng.choice([-1, 1], size=n).astype(np.int64),
              "tp": rng.choice(distances, size=n), "sl": rng.choice(distances, size=n),
              "duree_max": duree, "t_limite": _limites(rng, t_dec, duree)}
    return _melanger(rng, hasard, bords)


# ----------------------------------------------------------------------------------------------------------------
# fichiers pour MT5
# ----------------------------------------------------------------------------------------------------------------
def ecrire_ticks(chemin: Path, t, mid, demi) -> None:
    a = np.empty(t.shape[0], TYPE_TICK)
    a["ms"], a["milieu"], a["demi"] = t, mid, demi
    chemin.parent.mkdir(parents=True, exist_ok=True)
    a.tofile(chemin)


def ecrire_ordres(chemin: Path, o: dict) -> None:
    a = np.empty(o["t_dec"].shape[0], TYPE_ORDRE)
    a["minute"], a["sens"], a["objectif"], a["stop"] = o["t_dec"], o["sens"], o["tp"], o["sl"]
    a["duree_max"], a["limite"] = o["duree_max"], o["t_limite"]
    chemin.parent.mkdir(parents=True, exist_ok=True)
    a.tofile(chemin)


def compiler() -> dict:
    """Compile l'EA avec MetaEditor. Rend le résultat et le nom de l'EA dans le terminal."""
    if not (MT5_TERMINAL / "terminal64.exe").exists():
        raise Echec(f"MetaTrader 5 absent de {MT5_TERMINAL} : lancez d'abord outils/mt5/installer_mt5.sh")
    t0 = time.time()
    r = subprocess.run([str(OUTILS_MT5 / "compiler.sh"), str(SOURCE_EA)], capture_output=True, text=True)
    texte = r.stdout + r.stderr
    resultat = re.search(r"^Result: .*$", texte, re.M)
    place = re.search(r"dans le terminal : (.*)\.ex5", texte)
    if r.returncode != 0 or not resultat or not place:
        raise Echec(f"compilation de {SOURCE_EA.name} refusée (code {r.returncode}) :\n{texte[-2000:]}")
    ex5 = SOURCE_EA.with_suffix(".ex5")
    return {"resultat": resultat.group(0).strip(), "code_retour": r.returncode,
            "expert": place.group(1).split("\\MQL5\\Experts\\", 1)[1],
            "source": str(SOURCE_EA.relative_to(RACINE)), "source_sha256": hashlib.sha256(SOURCE_EA.read_bytes()).hexdigest(),
            "ex5_octets": ex5.stat().st_size, "ex5_sha256": hashlib.sha256(ex5.read_bytes()).hexdigest(),
            "duree_s": round(time.time() - t0, 1)}


def lancer_mt5(expert: str, nom: str, ticks: str, ordres: str, latence: int, dist_min: float, dossier: Path) -> dict:
    """Lance le testeur en mode 3 sur un essai. Rend le chemin du CSV de l'EA et ce que dit le journal."""
    assert nom.startswith("verif_mt5_")
    (mt5_commun() / f"{nom}.csv").unlink(missing_ok=True)
    if dossier.exists():
        shutil.rmtree(dossier)
    cmd = [str(OUTILS_MT5 / "tester.sh"), "--expert", expert, "--modele", "3", "--nom", nom, "--sortie", str(dossier),
           "--delai", "900",
           "--param", f"InpFichierTicks=scalpia\\{ticks}", "--param", f"InpFichierOrdres=scalpia\\{ordres}",
           "--param", f"InpFichierSortie=scalpia\\{nom}.csv",
           "--param", f"InpLatenceMs={latence}", "--param", f"InpDistMin={dist_min!r}"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    duree = time.time() - t0
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "sortie_tester.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
    journal = (dossier / "journal.txt").read_text(encoding="utf-8", errors="replace") if (dossier / "journal.txt").exists() else ""
    erreurs = re.findall(r"VERIF_ERREUR.*", journal)
    csv = dossier / "fichiers_ea" / f"{nom}.csv"
    if r.returncode != 0 or erreurs or not csv.exists():
        raise Echec(f"testeur MT5 : code {r.returncode}, {'; '.join(erreurs) or 'pas de CSV écrit par l EA'} "
                    f"(voir {dossier / 'sortie_tester.txt'})")
    res = {"csv": csv, "dossier": str(dossier), "duree_totale_s": round(duree, 1)}
    for cle, motif in (("build_terminal", r"MetaTrader 5 x64 build (\d+)"), ("build_agent", r"MetaTester 5 build (\d+)")):
        x = re.search(motif, journal)
        res[cle] = int(x.group(1)) if x else None
    x = re.search(r"Terminal\s+(MetaTrader 5 .*)", journal)
    res["ligne_version"] = x.group(1).strip() if x else None
    x = re.search(r"Terminal\s+(Windows .*)", journal)
    res["ligne_systeme"] = x.group(1).strip() if x else None
    x = re.search(r"\tVERIF (ticks=.*)", journal)
    res["ligne_ea"] = x.group(1).strip() if x else None
    x = re.search(r"duree_s=([0-9.]+)", res["ligne_ea"] or "")
    res["duree_calcul_s"] = float(x.group(1)) if x else None
    x = re.search(r"OnTester result (\S+)", journal)
    res["ontester"] = float(x.group(1)) if x else None
    return res


def lire_resultats(csv: Path, n: int) -> dict:
    """Relit le CSV écrit par l'EA : une ligne par ordre, puis une ligne FIN."""
    lignes = csv.read_text(encoding="ascii").splitlines()
    if len(lignes) != n + 2 or not lignes[0].startswith("ordre;etat;") or not lignes[-1].startswith("FIN;"):
        raise Echec(f"{csv} : {len(lignes)} lignes au lieu de {n + 2}, ou en-tête / ligne FIN absente")
    c = [x.split(";") for x in lignes[1:-1]]
    if any(len(x) != 11 for x in c) or [int(x[0]) for x in c] != list(range(n)):
        raise Echec(f"{csv} : ligne mal formée ou numéros d'ordre qui ne se suivent pas")
    fin = lignes[-1].split(";")
    if len(fin) != 11:
        raise Echec(f"{csv} : ligne FIN de {len(fin)} champs au lieu de 11 (EA d'une autre version ?)")
    bits = lambda j: np.array([int(x[j], 16) for x in c], dtype=np.uint64).view(np.float64)  # noqa: E731
    return {"etat": np.array([int(x[1]) for x in c], np.int64), "motif": np.array([int(x[2]) for x in c], np.int64),
            "t_entree_ms": np.array([int(x[3]) for x in c], np.int64), "prix_entree": np.array([float(x[4]) for x in c]),
            "t_sortie_ms": np.array([int(x[5]) for x in c], np.int64), "prix_sortie": np.array([float(x[6]) for x in c]),
            "prix_ref": np.array([float(x[7]) for x in c]),
            "bits_prix_entree": bits(8), "bits_prix_sortie": bits(9), "bits_prix_ref": bits(10),
            "fin": {"ordres": int(fin[1]), "ticks": int(fin[2]), "latence_ms": int(fin[3]),
                    "dist_min": float(np.array([int(fin[5], 16)], np.uint64).view(np.float64)[0]),
                    "total": float(np.array([int(fin[7], 16)], np.uint64).view(np.float64)[0]),
                    "eps": float(np.array([int(fin[9], 16)], np.uint64).view(np.float64)[0]),
                    "sans_limite": int(fin[10])}}


# ----------------------------------------------------------------------------------------------------------------
# comparaison
# ----------------------------------------------------------------------------------------------------------------
def _memes_bits(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.ascontiguousarray(a, np.float64).view(np.uint64) == np.ascontiguousarray(b, np.float64).view(np.uint64)


def champs_egaux(py: dict, mt: dict) -> dict:
    """Pour chaque champ, les ordres où le moteur Python et MT5 disent la même chose (prix à 1e-9 près)."""
    return {k: (np.abs(py[k] - mt[k]) <= TOLERANCE_PRIX) if k.startswith("prix") else (py[k] == mt[k]) for k in CHAMPS}


def comparer(o: dict, py: dict, mt: dict) -> dict:
    """Ordre par ordre : état identique, instants identiques, prix identiques à 1e-9 près."""
    n = o["t_dec"].shape[0]
    egal = champs_egaux(py, mt)
    identique = np.logical_and.reduce([egal[k] for k in CHAMPS])
    au_bit = identique.copy()
    decimal_exact = np.ones(n, bool)
    for k in ("prix_entree", "prix_sortie", "prix_ref"):
        au_bit &= _memes_bits(py[k], mt["bits_" + k])
        decimal_exact &= _memes_bits(mt[k], mt["bits_" + k])    # le nombre écrit en décimal par l'EA redonne les mêmes bits
    ecarts = []
    for i in np.where(~identique)[0][:20]:
        ecarts.append({"ordre": int(i),
                       "donnees": {k: (float(o[k][i]) if o[k].dtype.kind == "f" else int(o[k][i])) for k in o},
                       "champs_differents": [k for k in CHAMPS if not egal[k][i]],
                       "python": {k: (float(py[k][i]) if k.startswith("prix") else int(py[k][i])) for k in CHAMPS},
                       "mt5": {k: (float(mt[k][i]) if k.startswith("prix") else int(mt[k][i])) for k in CHAMPS}})
    return {"ordres": int(n), "identiques": int(identique.sum()), "identiques_au_bit": int(au_bit.sum()),
            "ecriture_decimale_exacte": int(decimal_exact.sum()), "ecarts": ecarts}


def total_points(o: dict, r: dict) -> float:
    """Somme des gains en points des ordres exécutés, additionnés un par un dans l'ordre du fichier (comme l'EA)."""
    total = 0.0
    for s, e, pe, ps in zip(o["sens"].tolist(), r["etat"].tolist(), r["prix_entree"].tolist(), r["prix_sortie"].tolist()):
        if e != 0:
            total += float(s) * (ps - pe)
    return total


def regles_rencontrees(t: np.ndarray, o: dict, r: dict, latence: int, dist_min: float) -> dict:
    """Compte, dans le résultat du moteur Python, les ordres qui sont passés par chaque règle (pour savoir ce que
    l'essai a vraiment vérifié). Ne sert pas à la comparaison."""
    m = t.shape[0]
    td = o["t_dec"] * 1000
    i0 = np.searchsorted(t, td, side="left")
    i0b = np.minimum(i0, m - 1)
    sans_tick = (i0 >= m) | (t[i0b] >= td + 60000)
    distance = ~sans_tick & ((o["tp"] < dist_min) | (o["sl"] < dist_min))
    e = r["etat"]
    execute = e > 0
    echeance = np.minimum(o["t_limite"], SANS_LIMITE) * 1000           # la borne du moteur : pas de débordement
    par_duree = (o["duree_max"] > 0) & (td + o["duree_max"] * 1000 < echeance)
    echeance_limite = echeance
    echeance = np.where(par_duree, td + o["duree_max"] * 1000, echeance)
    arrivee = t[i0b] + latence
    ie = np.searchsorted(t, arrivee, side="right") - 1
    j = np.minimum(np.maximum(ie + 1, np.searchsorted(t, echeance, side="left")), m - 1)   # tick où la sortie est décidée
    au_temps = (e == 4) | (e == 5)
    niv_sl = r["prix_ref"] - o["sens"] * o["sl"]
    c = lambda x: int(np.count_nonzero(x))  # noqa: E731
    return {
        "etats": {str(k): c(e == k) for k in range(7) if c(e == k)},
        "non_executes_minute_sans_tick": c(sans_tick),
        "dont_premier_tick_exactement_60_s_apres": c(sans_tick & (i0 < m) & (t[i0b] == td + 60000)),
        "non_executes_distance_trop_petite": c(distance),
        "non_executes_niveau_deja_atteint": c(~execute & ~sans_tick & ~distance),
        "decides_sur_un_tick_a_l_heure_exacte_du_debut_de_minute": c(~sans_tick & (t[i0b] == td)),
        "decides_sur_un_tick_suivi_d_un_tick_a_la_meme_milliseconde": c(~sans_tick & (i0b + 1 < m) & (t[np.minimum(i0b + 1, m - 1)] == t[i0b])),
        "executes_a_une_autre_cotation_que_celle_de_la_decision": c(execute & (ie != i0b)),
        "executes_avec_un_tick_a_l_heure_exacte_d_arrivee_de_l_ordre": c(execute & (t[ie] == arrivee) & (ie != i0b)),
        "sortie_objectif": c(e == 1), "sortie_stop": c(e == 2),
        "stop_touche_exactement_au_niveau": c((e == 2) & (r["prix_sortie"] == niv_sl)),
        "stop_touche_a_la_marge_pres_sans_egalite_exacte": c((e == 2) & (r["prix_sortie"] != niv_sl)
                                                             & (np.abs(r["prix_sortie"] - niv_sl) <= moteur_ticks.EPS)),
        "sortie_duree_maximale": c(e == 4), "sortie_instant_limite": c(e == 5),
        "dont_instant_limite_egal_a_la_fin_de_la_duree": c((e == 5) & (o["duree_max"] > 0) & (td + o["duree_max"] * 1000 == echeance_limite)),
        "ordres_dont_l_instant_limite_depasse_la_borne": c(o["t_limite"] > SANS_LIMITE),
        "dont_executes": c(execute & (o["t_limite"] > SANS_LIMITE)),
        "sorties_decidees_sur_un_tick_a_l_heure_exacte_de_l_echeance": c(au_temps & (t[j] == echeance)),
        "stop_ou_objectif_pendant_le_delai_de_la_sortie": c(((e == 1) | (e == 2)) & (r["t_sortie_ms"] >= echeance)),
        "position_ouverte_a_la_fin_des_donnees": c(e == 6),
        "dont_sortie_datee_a_l_heure_d_entree_plus_tardive_que_le_dernier_tick": c((e == 6) & (r["t_sortie_ms"] > t[-1])),
        "ordre_d_entree_en_route_a_la_fin_des_donnees": c(execute & (r["t_entree_ms"] >= t[-1])),
        "ordre_de_sortie_en_route_a_la_fin_des_donnees": c(au_temps & (r["t_sortie_ms"] >= t[-1])),
        "motif_python": np.where(execute, 0, np.where(sans_tick, 1, np.where(distance, 2, 3))),
    }


# ----------------------------------------------------------------------------------------------------------------
# un essai
# ----------------------------------------------------------------------------------------------------------------
def essai(expert: str, travail: Path, modifies: list, symbole: str, mois: str, famille: str, nom_fichiers: str,
          t, mid, demi, o: dict, latence: int, dist_min: float) -> dict:
    nom = f"{nom_fichiers}_{latence}ms" + (f"_dm{round(dist_min * 1000)}" if famille in ("artificiel", "decimal") else "")
    res = {"symbole": symbole, "mois": mois, "famille": famille, "latence_ms": int(latence), "dist_min": float(dist_min),
           "ticks": int(t.shape[0]), "ordres": int(o["t_dec"].shape[0]), "identiques": 0}
    try:
        t0 = time.time()
        py = moteur_ticks.simuler_ticks(t, mid, demi, o, latence_ms=latence, dist_min=dist_min)
        duree_py = time.time() - t0
        mt = lancer_mt5(expert, nom, f"{nom_fichiers}.ticks", f"{nom_fichiers}.ordres", latence, dist_min, travail / nom)
        r = lire_resultats(mt["csv"], res["ordres"])
        if (r["fin"]["ticks"], r["fin"]["latence_ms"], r["fin"]["dist_min"]) != (res["ticks"], latence, dist_min):
            raise Echec(f"l'EA n'a pas lu les mêmes données : {r['fin']} (attendu {res['ticks']} ticks, {latence} ms, {dist_min})")
        if not _memes_bits(np.array([r["fin"]["eps"]]), np.array([moteur_ticks.EPS]))[0] or r["fin"]["sans_limite"] != SANS_LIMITE:
            raise Echec(f"l'EA n'a pas les constantes du moteur : marge {r['fin']['eps']!r} (moteur {moteur_ticks.EPS!r}), "
                        f"borne de l'instant limite {r['fin']['sans_limite']} (moteur {SANS_LIMITE})")
        res.update(comparer(o, py, r))
        regles = regles_rencontrees(t, o, py, latence, dist_min)
        res["motifs_de_non_execution_identiques"] = int((regles.pop("motif_python") == r["motif"]).sum())
        total = total_points(o, py)
        res["total_points_python"] = total
        res["total_points_mt5"] = r["fin"]["total"]
        res["total_identique_au_bit"] = bool(_memes_bits(np.array([total]), np.array([r["fin"]["total"]]))[0])
        res["ontester_journal"] = mt["ontester"]
        res["regles_rencontrees"] = regles
        res["durees_s"] = {"moteur_python": round(duree_py, 3), "calcul_mt5": mt["duree_calcul_s"],
                           "lancement_mt5_total": mt["duree_totale_s"]}
        res["mt5"] = {k: mt[k] for k in ("build_terminal", "build_agent", "ligne_version", "ligne_systeme", "ligne_ea", "dossier")}
        # contre-épreuves : avec une règle changée dans le moteur Python, combien d'ordres ne sont plus identiques à MT5 ?
        if modifies:
            res["contre_epreuves"] = {}
            for nom_regle, _, simuler in modifies:
                autre = simuler(t, mid, demi, o, latence_ms=latence, dist_min=dist_min)
                egal = champs_egaux(autre, r)
                res["contre_epreuves"][nom_regle] = int(res["ordres"] - np.logical_and.reduce([egal[k] for k in CHAMPS]).sum())
    except Echec as x:
        res["erreur"] = str(x)
    except (OSError, ValueError, IndexError, KeyError) as x:      # fichier illisible, CSV abîmé... : l'essai est en échec
        res["erreur"] = f"{type(x).__name__} : {x}"
    ok = "erreur" not in res and res["identiques"] == res["ordres"]
    print(f"  {symbole} {mois} {famille}, latence {latence} ms, distance minimale {dist_min:g} : "
          + (f"ÉCHEC : {res['erreur']}" if "erreur" in res else
             f"{res['identiques']}/{res['ordres']} ordres identiques (au bit près : {res['identiques_au_bit']}) "
             f"{'OK' if ok else 'ÉCARTS'} ; MT5 {res['durees_s']['calcul_mt5']} s de calcul, "
             f"{res['durees_s']['lancement_mt5_total']} s au total"), flush=True)
    return res


def recoupement_verif_moteur(sym: str, mois: str, essais: list, ordres: dict) -> dict:
    """Compare avec le rapport de outils/verif_moteur.py pour ce mois : mêmes ordres (empreinte), mêmes ticks (nombre), et
    alors même nombre d'ordres exécutés par le moteur exact. Information seulement ; quand la comparaison est
    impossible, « impossible » dit pourquoi."""
    f = verif_moteur.chemin_rapport(sym, mois)
    nom = _rel(f) if f.is_relative_to(RACINE) else str(f)
    if not f.exists():
        return {"rapport": nom, "impossible": "ce rapport n'existe pas : lancer outils/verif_moteur.py sur ce mois"}
    v = json.loads(f.read_text(encoding="utf-8"))
    res = {"rapport": nom, "ordres_rapport": v.get("n_ordres"), "ticks_rapport": v.get("ticks"), "latences": {}}
    if v.get("empreinte_ordres") is None:
        return res | {"impossible": "rapport écrit par une ancienne version de outils/verif_moteur.py (sans empreinte des ordres) : le relancer"}
    if v["empreinte_ordres"] != verif_moteur.empreinte_ordres(ordres):
        return res | {"impossible": f"ordres différents ({v.get('n_ordres')} dans le rapport, {ordres['t_dec'].shape[0]} ici) : nombre d'ordres "
                                    "demandé, réglages du laboratoire ou données changés depuis ce rapport"}
    for e in essais:
        cle = f"latence_{e['latence_ms']}ms"
        if e["symbole"] != sym or e["mois"] != mois or e["famille"] != "verif_moteur" or cle not in v or "regles_rencontrees" not in e:
            continue
        if v.get("ticks") != e["ticks"]:
            return res | {"impossible": f"ticks différents : {v.get('ticks')} dans le rapport, {e['ticks']} ici"}
        ici = e["ordres"] - e["regles_rencontrees"]["etats"].get("0", 0)
        res["latences"][cle] = {"executes_rapport": v[cle].get("executes_ticks"), "executes_ici": ici,
                                "identique": v[cle].get("executes_ticks") == ici}
    return res if res["latences"] else res | {"impossible": "aucun essai terminé à une latence présente dans le rapport"}


def _rel(chemin: Path) -> str:
    return str(Path(chemin).relative_to(RACINE))


def tentatives_testeur_officiel(travail: Path) -> list:
    """Tente de lancer la simulation d'ordres OFFICIELLE du testeur MT5 (modes 0, 1, 2 et 4) avec l'EA d'essai
    outils/mt5/essai/EssaiMinimal.mq5 sur le symbole personnalisé ESSAI_SC (ticks ARTIFICIELS : aucune donnée de
    marché, aucune donnée scellée). Sans compte connu du terminal, le testeur refuse de démarrer (code 3 de
    outils/mt5/tester.sh). Le journal, la configuration et la sortie de chaque tentative sont copiés dans
    rapports/etape1/mt5_tentatives/ : ce sont les preuves."""
    res = []
    for modele, mode in MODELES_OFFICIELS.items():
        nom = f"officiel_modele{modele}"
        dossier = travail / nom
        if dossier.exists():
            shutil.rmtree(dossier)
        arguments = ["--expert", str(EA_D_ESSAI), "--modele", str(modele), "--symbole", SYMBOLE_D_ESSAI,
                     "--du", "2026.11.02", "--au", "2026.11.07", "--nom", nom, "--sortie", str(dossier), "--delai", "600"]
        t0 = time.time()
        r = subprocess.run([str(OUTILS_MT5 / "tester.sh")] + arguments, capture_output=True, text=True)
        journal = (dossier / "journal.txt").read_text(encoding="utf-8", errors="replace") if (dossier / "journal.txt").exists() else ""
        ligne = next((x.strip() for x in journal.splitlines() if REFUS_SANS_COMPTE in x), None)
        garde = DOSSIER_TENTATIVES / f"modele{modele}"
        garde.mkdir(parents=True, exist_ok=True)
        for f in ("journal.txt", "config.ini"):
            if (dossier / f).exists():
                shutil.copyfile(dossier / f, garde / f)
            else:
                (garde / f).unlink(missing_ok=True)
        (garde / "sortie_tester.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
        res.append({"modele": modele, "mode": mode,
                    "commande": "outils/mt5/tester.sh --expert outils/mt5/essai/EssaiMinimal.mq5 " + " ".join(arguments[2:-4]),
                    "symbole": f"{SYMBOLE_D_ESSAI} (symbole personnalisé, ticks artificiels)",
                    "code_retour": r.returncode, "refus_sans_compte": bool(r.returncode == 3 and ligne),
                    "ligne_du_journal": ligne, "journal": _rel(garde / "journal.txt") if (garde / "journal.txt").exists() else None,
                    "configuration": _rel(garde / "config.ini") if (garde / "config.ini").exists() else None,
                    "sortie": _rel(garde / "sortie_tester.txt"),
                    "date_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "duree_s": round(time.time() - t0, 1)})
        print(f"  testeur officiel, mode {modele} ({mode}) : code {r.returncode}"
              + (" — refus : aucun compte connu du terminal" if res[-1]["refus_sans_compte"] else ""), flush=True)
    return res


def piece_de_la_porte(rapport: dict, tentatives: list, sortie: Path) -> dict:
    """La pièce lue par la porte 1 (rapports/etape1/verif_mt5.json), écrite seulement après un essai complet."""
    from outils import empreintes
    resume = rapport["resume"]
    rejeu_ok = bool(rapport["statut"] == "IDENTIQUE" and resume["ordres"] > 0 and resume["identiques"] == resume["ordres"]
                    and resume.get("contre_epreuves", 0) == len(REGLES_CHANGEES)
                    and resume.get("contre_epreuves_vues") == resume.get("contre_epreuves"))
    refus = [x for x in tentatives if x["refus_sans_compte"]]
    lances = [x for x in tentatives if x["code_retour"] == 0]
    if lances:
        statut = "TESTEUR_OFFICIEL_DISPONIBLE"
        raison = ("Le testeur d'ordres officiel a démarré (modes " + ", ".join(str(x["modele"]) for x in lances) + ") : un compte est "
                  "connu du terminal. La comparaison trade par trade avec le testeur officiel est donc possible et reste à faire.")
    elif len(refus) == len(tentatives) and len(refus) >= 3:
        statut = "NON_VERIFIE_DANS_MT5"
        raison = ("Le testeur d'ordres officiel de MetaTrader 5 refuse de démarrer sans compte de trading connu du terminal : les "
                  f"{len(refus)} modes avec ordres (" + ", ".join(str(x["modele"]) for x in refus) + ") répondent « " + REFUS_SANS_COMPTE
                  + " ». Créer ou connecter un compte m'est interdit (aucune création de compte, aucun mot de passe) : la comparaison "
                  "avec le testeur officiel est à faire par le propriétaire, une fois connecté (docs/A_FAIRE_PAR_MOI.md). À la place, "
                  "les règles du moteur ont été écrites une seconde fois en MQL5, compilées par MetaEditor et exécutées par le testeur "
                  "MT5 en mode calculs mathématiques, puis comparées ordre par ordre au moteur (rejeu_mql5).")
    else:
        statut = "TENTATIVES_EN_ECHEC"
        raison = ("Les tentatives de lancement du testeur officiel n'ont ni démarré ni été refusées pour absence de compte : codes "
                  + ", ".join(f"mode {x['modele']} = {x['code_retour']}" for x in tentatives) + ". Voir les journaux gardés.")
    return {"statut": statut, "raison": raison, "tentatives": tentatives,
            "rejeu_mql5": {"ok": rejeu_ok, "identiques": resume["identiques"], "ordres": resume["ordres"],
                           "identiques_au_bit": resume["identiques_au_bit"], "essais": resume["essais"],
                           "contre_epreuves": resume.get("contre_epreuves"), "contre_epreuves_vues": resume.get("contre_epreuves_vues"),
                           "empreinte_moteur_ticks": empreintes.empreinte_groupe("moteur_ticks"),
                           "source_mql5": _rel(SOURCE_EA), "source_mql5_sha256": hashlib.sha256(SOURCE_EA.read_bytes()).hexdigest(),
                           "mt5_build": rapport.get("mt5_build"), "rapport": _rel(sortie),
                           "rapport_sha256": hashlib.sha256(sortie.read_bytes()).hexdigest()},
            "programmes_mt5": {f: hashlib.sha256((RACINE / f).read_bytes()).hexdigest() for f in empreintes.JUGES if f.startswith("outils/mt5/")},
            "a_faire_par_le_proprietaire": "docs/A_FAIRE_PAR_MOI.md : comparaison avec le testeur d'ordres officiel sur le compte de démonstration",
            "date_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}


def main() -> int:
    p = argparse.ArgumentParser(description="Vérifie le moteur exact au tick contre MetaTrader 5 (mode calculs mathématiques).")
    p.add_argument("sym", nargs="?")
    p.add_argument("mois", nargs="?", help="AAAA-MM, avant 2025-12")
    p.add_argument("--n", type=int, default=N_PAR_DEFAUT, help="nombre d'ordres par essai")
    p.add_argument("--latences", default=LATENCES_PAR_DEFAUT, help="latences en millisecondes")
    p.add_argument("--familles", default=FAMILLES_PAR_DEFAUT)
    p.add_argument("--sortie", default=str(SORTIE_PAR_DEFAUT))
    p.add_argument("--travail", default=str(MT5_RACINE / "rapports" / "verif_mt5"), help="dossier des résultats de chaque essai")
    p.add_argument("--garder-fichiers", action="store_true", help="ne pas effacer les fichiers de ticks et d'ordres")
    p.add_argument("--sans-contre-epreuves", action="store_true", help="ne pas essayer les règles changées (plus rapide)")
    a = p.parse_args()
    if (a.sym is None) != (a.mois is None):
        p.error("donnez le symbole ET le mois, ou aucun des deux")
    paires = [(a.sym, a.mois)] if a.sym else ESSAIS_PAR_DEFAUT
    for sym, mois in paires:                        # refus avant tout travail : la zone de recherche seulement
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mois):
            p.error(f"mois « {mois} » : écrivez AAAA-MM")
        if acces._s(_bornes_du_mois(mois)[3]) > scelle.debut_controle():
            p.error(f"{sym} {mois} refusé : ce script ne lit que la zone de recherche (mois avant 2025-12).")
    latences = [int(x) for x in a.latences.split(",")]
    familles = a.familles.split(",")
    inconnues = sorted(set(familles) - set(FAMILLES_PAR_DEFAUT.split(",")))
    if inconnues:
        p.error(f"familles inconnues : {inconnues}")
    travail = Path(a.travail)
    # essai complet : tout par défaut. Lui seul écrit la pièce de la porte 1 et tente le testeur officiel.
    complet = (a.sym is None and a.n == N_PAR_DEFAUT and a.latences == LATENCES_PAR_DEFAUT and a.familles == FAMILLES_PAR_DEFAUT
               and Path(a.sortie).resolve() == SORTIE_PAR_DEFAUT.resolve() and not a.sans_contre_epreuves)
    debut = time.time()
    rapport = {"statut": "ECHEC", "date_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "commande": ("python outils/verif_mt5.py " + " ".join(sys.argv[1:])).strip(),
               "moteur_python": {"fichier": "labo/moteur_ticks.py",
                                 "sha256": hashlib.sha256((RACINE / "labo" / "moteur_ticks.py").read_bytes()).hexdigest()},
               "ce_qui_est_verifie": "Le code MQL5 outils/mt5/VerifMoteur.mq5, compilé par MetaEditor et exécuté par le testeur "
                                     "MT5 en mode calculs mathématiques, donne les mêmes trades que labo/moteur_ticks.py.",
               "ce_qui_n_est_pas_verifie": "La simulation d'ordres officielle du testeur MT5 (modes avec ordres) : elle refuse de "
                                           "démarrer sans compte.",
               "tolerance_prix": TOLERANCE_PRIX, "graine": GRAINE, "essais": []}
    fichiers = []
    try:
        print("compilation de VerifMoteur.mq5 avec MetaEditor...", flush=True)
        rapport["compilation"] = compiler()
        expert = rapport["compilation"]["expert"]
        print(f"  {rapport['compilation']['resultat']}", flush=True)
        modifies = [] if a.sans_contre_epreuves else moteurs_modifies()
        for sym, mois in paires:
            if not set(familles) & {"verif_moteur", "couverture"}:
                break
            t0 = time.time()
            t, mid, lecture = lire_ticks(sym, mois)
            spread = couts.spread_annonce(sym)
            sec = np.unique(t // 1000)
            lecture["secondes_avec_tick"] = int(sec.shape[0])
            lecture["memes_secondes_que_la_couche_s1"] = memes_secondes_que_s1(sym, mois, sec)
            rapport.setdefault("lecture_des_ticks", {})[f"{sym}_{mois}"] = lecture
            reculs = lecture["reculs_du_temps_dans_le_fichier"]
            base = f"verif_mt5_{sym}_{mois.replace('-', '_')}"
            print(f"{sym} {mois} : {t.shape[0]} ticks lus en {time.time() - t0:.1f} s"
                  + (f" ({reculs} recul(s) du temps dans le fichier : ticks remis dans l'ordre)" if reculs else "")
                  + {True: " ; mêmes secondes que la couche S1", False: " ; ATTENTION : secondes différentes de la couche S1",
                     None: ""}[lecture["memes_secondes_que_la_couche_s1"]], flush=True)
            labo = marche_du_mois(sym, mois)
            demi = demi_spread_du_laboratoire(labo, t)                   # demi-spread du modèle de coûts (heure, agitation)
            if "verif_moteur" in familles:
                o = ordres_verif_moteur(labo, sym, a.n)
                ecrire_ticks(mt5_commun() / f"{base}_vm.ticks", t, mid, demi)
                ecrire_ordres(mt5_commun() / f"{base}_vm.ordres", o)
                fichiers += [mt5_commun() / f"{base}_vm.ticks", mt5_commun() / f"{base}_vm.ordres"]
                for lat in latences:
                    rapport["essais"].append(essai(expert, travail, modifies, sym, mois, "verif_moteur", f"{base}_vm", t, mid, demi, o, lat, 0.0))
                if not a.garder_fichiers:
                    (mt5_commun() / f"{base}_vm.ticks").unlink(missing_ok=True)
                x = recoupement_verif_moteur(sym, mois, rapport["essais"], o)
                rapport.setdefault("recoupement_avec_verif_moteur", {})[f"{sym}_{mois}"] = x
                if "impossible" in x:
                    print(f"  recoupement avec outils/verif_moteur.py impossible : {x['impossible']}", flush=True)
            if "couverture" in familles:
                dist_min = round(0.75 * spread * 8) / 8                  # proche de 0,75 spread, exact en binaire
                rng = np.random.default_rng([GRAINE, 1])
                o = ordres_couverture(rng, t, sec, a.n, spread)
                ecrire_ticks(mt5_commun() / f"{base}_couv.ticks", t, mid, demi)
                ecrire_ordres(mt5_commun() / f"{base}_couv.ordres", o)
                fichiers += [mt5_commun() / f"{base}_couv.ticks", mt5_commun() / f"{base}_couv.ordres"]
                for lat in latences:
                    rapport["essais"].append(essai(expert, travail, modifies, sym, mois, "couverture", f"{base}_couv", t, mid, demi, o, lat, dist_min))
                if not a.garder_fichiers:
                    (mt5_commun() / f"{base}_couv.ticks").unlink(missing_ok=True)
        if "artificiel" in familles:
            rng = np.random.default_rng([GRAINE, 2])
            t, mid, demi = ticks_artificiels(rng, 300_000)
            o = ordres_artificiels(rng, t, a.n)
            base = "verif_mt5_artificiel"
            print(f"ticks artificiels : {t.shape[0]} ticks", flush=True)
            ecrire_ticks(mt5_commun() / f"{base}.ticks", t, mid, demi)
            ecrire_ordres(mt5_commun() / f"{base}.ordres", o)
            fichiers += [mt5_commun() / f"{base}.ticks", mt5_commun() / f"{base}.ordres"]
            for lat, dm in [(x, DIST_MIN_ARTIFICIEL) for x in latences] + ESSAIS_ARTIFICIELS_EN_PLUS:
                rapport["essais"].append(essai(expert, travail, modifies, "ARTIFICIEL", "aucun", "artificiel", base, t, mid, demi, o, lat, dm))
        if "decimal" in familles:
            rng = np.random.default_rng([GRAINE, 3])
            t, mid, demi = ticks_decimaux(rng, 300_000)
            o = ordres_artificiels(rng, t, a.n, DISTANCES_DECIMALES)
            base = "verif_mt5_decimal"
            print(f"ticks décimaux : {t.shape[0]} ticks", flush=True)
            ecrire_ticks(mt5_commun() / f"{base}.ticks", t, mid, demi)
            ecrire_ordres(mt5_commun() / f"{base}.ordres", o)
            fichiers += [mt5_commun() / f"{base}.ticks", mt5_commun() / f"{base}.ordres"]
            for lat, dm in ESSAIS_DECIMAUX:
                rapport["essais"].append(essai(expert, travail, modifies, "DECIMAL", "aucun", "decimal", base, t, mid, demi, o, lat, dm))
    except (Echec, OSError) as x:
        rapport["erreur"] = str(x)
        print(f"ÉCHEC : {x}", flush=True)
    finally:
        if not a.garder_fichiers:
            for f in fichiers:
                f.unlink(missing_ok=True)
            for f in mt5_commun().glob("verif_mt5_*.csv") if mt5_commun().exists() else []:
                f.unlink(missing_ok=True)

    essais = rapport["essais"]
    builds = sorted({e["mt5"]["build_terminal"] for e in essais if "mt5" in e and e["mt5"]["build_terminal"]})
    rapport["mt5_build"] = builds[0] if len(builds) == 1 else builds
    lignes = sorted({e["mt5"]["ligne_version"] for e in essais if "mt5" in e and e["mt5"]["ligne_version"]})
    rapport["mt5_ligne_du_journal"] = lignes[0] if len(lignes) == 1 else lignes
    nb_ordres = sum(e["ordres"] for e in essais)
    nb_identiques = sum(e["identiques"] for e in essais)
    en_echec = [e for e in essais if "erreur" in e]
    if "erreur" in rapport or en_echec or not essais:
        rapport["statut"] = "ECHEC"
    elif nb_identiques == nb_ordres:
        rapport["statut"] = "IDENTIQUE"
    else:
        rapport["statut"] = "ECARTS"
    rapport["essai_complet"] = bool(complet)
    rapport["resume"] = {"essais": len(essais), "essais_en_echec": len(en_echec), "ordres": nb_ordres, "identiques": nb_identiques,
                         "identiques_au_bit": sum(e.get("identiques_au_bit", 0) for e in essais),
                         "totaux_identiques_au_bit": sum(bool(e.get("total_identique_au_bit")) for e in essais),
                         "duree_totale_s": round(time.time() - debut, 1)}
    if any("contre_epreuves" in e for e in essais):
        bilan = []
        for nom_regle, quoi, _ in REGLES_CHANGEES:
            vus = [(e, e["contre_epreuves"][nom_regle]) for e in essais if e.get("contre_epreuves", {}).get(nom_regle)]
            bilan.append({"regle_changee": nom_regle, "ce_qui_change": quoi,
                          "ordres_differents": sum(nb for _, nb in vus), "essais_qui_voient_la_difference": len(vus),
                          "par_famille": {f: sum(nb for e, nb in vus if e["famille"] == f)
                                          for f in sorted({e["famille"] for e in essais})}})
        rapport["contre_epreuves"] = bilan
        rapport["resume"]["contre_epreuves"] = len(bilan)
        rapport["resume"]["contre_epreuves_vues"] = sum(b["ordres_differents"] > 0 for b in bilan)
    sortie = Path(a.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(rapport, indent=1, ensure_ascii=False), encoding="utf-8")
    toutes_vues = True
    if "contre_epreuves" in rapport:
        toutes_vues = rapport["resume"]["contre_epreuves_vues"] == rapport["resume"]["contre_epreuves"]
        print(f"contre-épreuves : {rapport['resume']['contre_epreuves_vues']} règles changées sur "
              f"{rapport['resume']['contre_epreuves']} sont vues par la comparaison"
              + "".join(f"\n  PAS VUE : {b['regle_changee']} ({b['ce_qui_change']})" for b in rapport["contre_epreuves"]
                        if not b["ordres_differents"]), flush=True)
    print(f"STATUT : {rapport['statut']} — {nb_identiques}/{nb_ordres} ordres identiques sur {len(essais)} essais, "
          f"MT5 build {rapport['mt5_build']}, {rapport['resume']['duree_totale_s']} s ; rapport : {sortie}", flush=True)
    if complet and rapport["statut"] != "ECHEC":
        print("simulation d'ordres officielle du testeur MT5 : tentatives de lancement...", flush=True)
        piece = piece_de_la_porte(rapport, tentatives_testeur_officiel(travail), sortie)
        PIECE_DE_LA_PORTE.write_text(json.dumps(piece, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"PIÈCE DE LA PORTE 1 : {piece['statut']} ; rejeu MQL5 valable : {piece['rejeu_mql5']['ok']} ; {_rel(PIECE_DE_LA_PORTE)}",
              flush=True)
    elif not complet:
        print(f"essai partiel : {_rel(PIECE_DE_LA_PORTE)} n'est pas écrit (il faut l'essai complet, sans argument)", flush=True)
    if rapport["statut"] == "IDENTIQUE" and not toutes_vues:
        return 1
    return {"IDENTIQUE": 0, "ECARTS": 1}.get(rapport["statut"], 2)


if __name__ == "__main__":
    sys.exit(main())
