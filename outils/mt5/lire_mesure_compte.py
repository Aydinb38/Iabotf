#!/usr/bin/env python3
"""Lit ScalpIA_mesure_compte.json (écrit par outils/mt5/MesureCompte.mq5) et le compare à ce que le projet croyait.

    python3 outils/mt5/lire_mesure_compte.py ScalpIA_mesure_compte.json
    python3 outils/mt5/lire_mesure_compte.py ScalpIA_mesure_compte.json --ecrire <dossier>

1. contrôle la forme du fichier (tronqué, champ absent, nombre écrit en texte...) ;
2. affiche, indice par indice, ce que la mesure confirme, contredit ou apprend par rapport à
   labo/config/indices_fusion.json et labo/config/horaires_fusion.json ;
3. avec --ecrire, écrit trois fichiers PROPOSÉS (indices_fusion.mesure.json, horaires_fusion.mesure.json,
   spreads_par_heure.mesure.json) dans le dossier donné. labo/config n'est jamais modifié.

Codes de retour : 0 = lu ; 1 = fichier illisible ou mal formé ; 2 = mauvais usage ;
3 = REFUSÉ, le fichier semble contenir un numéro de compte, un nom ou un mot de passe.

Format du fichier : docs/recherche/outils_mt5_proprietaire.md
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from outils.temps import heure_ete_us  # noqa: E402

CONFIG = RACINE / "labo" / "config"
JOURS = ("dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi")
CLES_JOURS = tuple(str(k) for k in range(7))
CLES_HEURES = tuple(str(k) for k in range(24))
# modes où le gain vaut (écart de prix) x taille de contrat x lots, d'après la documentation MQL5 (ENUM_SYMBOL_CALC_MODE) ;
# en mode FUTURES la formule passe par TickPrice / TickSize
MODES_CONTRAT = {"SYMBOL_CALC_MODE_FOREX", "SYMBOL_CALC_MODE_FOREX_NO_LEVERAGE", "SYMBOL_CALC_MODE_CFD",
                 "SYMBOL_CALC_MODE_CFDINDEX", "SYMBOL_CALC_MODE_CFDLEVERAGE"}
CONFIRME, CONTREDIT, NOUVEAU, ABSENT = "confirmé", "CONTREDIT", "nouveau", "non mesuré"


class MauvaisFichier(Exception):
    """Fichier illisible ou mal formé (code 1)."""


class SecretTrouve(Exception):
    """Le fichier semble contenir un renseignement personnel (code 3)."""


# ---------------------------------------------------------------- renseignements personnels
CLES_INTERDITES = re.compile(
    r"login|titulaire|proprietaire|password|passwd|mot_?de_?passe|investisseur|e_?mail|telephone|iban|adresse"
    r"|(numero|num|nom|name|number|id)_?(du_|de_|of_)?_?(compte|account|client|user|utilisateur)"
    r"|(compte|account|client|user)_?(numero|num|nom|name|number|id)$", re.I)
CLES_COMPTE = {
    "societe": str, "serveur": str, "type": str, "devise": str, "devise_decimales": int, "levier": int,
    "mode_marge": str, "appel_de_marge": float, "stop_out": float, "stop_out_mode": str,
    "ordres_en_attente_max": int, "trading_autorise": bool, "experts_autorises": bool,
    "couverture_autorisee": bool, "fermeture_fifo": bool,
}


def chercher_secrets(texte: str) -> None:
    """Contrôle fait sur le texte brut, avant toute lecture : marche aussi sur un fichier tronqué.

    Le message ne répète jamais la valeur trouvée."""
    for cle in re.findall(r'"((?:[^"\\]|\\.){1,80})"\s*:', texte):
        if CLES_INTERDITES.search(cle.replace(" ", "_").replace("-", "_")):
            raise SecretTrouve(f"le champ « {re.sub(chr(92) + 'd', 'x', cle)} » ressemble à un renseignement personnel")
    if re.search(r"[A-Za-z]:\\\\+Users\\\\", texte, re.I):
        raise SecretTrouve("un chemin Windows « ...\\Users\\... » contient souvent le nom de la personne")


# plus grandes valeurs plausibles des nombres du compte et du terminal : au-delà, ce peut être un numéro de compte
BORNES = {("compte", "devise_decimales"): 8, ("compte", "levier"): 10_000, ("compte", "appel_de_marge"): 100_000,
          ("compte", "stop_out"): 100_000, ("compte", "ordres_en_attente_max"): 100_000, ("terminal", "build"): 99_999,
          ("terminal", "ping_ms"): 99_999}


def controler_contenu(o, schema, ou: str = "") -> None:
    """Liste blanche : toute clé que MesureCompte n'écrit pas fait refuser le fichier, à n'importe quel niveau, ainsi que
    toute suite de 6 chiffres ou plus dans un texte. Les messages ne répètent ni la valeur, ni une clé inconnue.

    `schema` : dictionnaire clé -> sous-schéma ; la clé « * » accepte n'importe quel nom (les indices)."""
    if isinstance(o, dict):
        for cle, v in o.items():
            sous = schema if isinstance(schema, dict) else {}
            if re.search(r"\d{6,}", cle) or (
                    cle not in sous and not ("*" in sous and re.fullmatch(r"[A-Za-z0-9._#&+-]{1,31}", cle))):
                raise SecretTrouve(f"la partie « {ou or 'racine'} » contient un champ que MesureCompte n'écrit pas")
            controler_contenu(v, sous.get(cle, sous.get("*")), f"{ou}.{cle}" if ou else cle)
    elif isinstance(o, list):
        for v in o:
            controler_contenu(v, schema, ou)
    elif isinstance(o, str) and re.search(r"\d{6,}", o):
        raise SecretTrouve(f"le texte « {ou} » contient une longue suite de chiffres")


def controler_bornes(d: dict) -> None:
    for (partie, cle), maxi in BORNES.items():
        v = d[partie].get(cle) if isinstance(d.get(partie), dict) else None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) > maxi:
            raise SecretTrouve(f"le champ « {partie}.{cle} » est un nombre trop grand pour être vrai (numéro de compte ?)")


# ---------------------------------------------------------------- forme du fichier
NOMBRE, ENTIER, TEXTE, LOGIQUE = float, int, str, bool
NOMS_TYPES = {float: "un nombre", int: "un nombre entier", str: "un texte", bool: "vrai ou faux", dict: "un objet",
              list: "une liste"}
FICHE = {
    "description": TEXTE, "chemin": TEXTE, "devise_base": TEXTE, "devise_profit": TEXTE, "devise_marge": TEXTE,
    "decimales": ENTIER, "point": NOMBRE, "tick_taille": NOMBRE, "tick_valeur": NOMBRE, "tick_valeur_profit": NOMBRE,
    "tick_valeur_perte": NOMBRE, "taille_contrat": NOMBRE, "lot_min": NOMBRE, "pas_lot": NOMBRE, "lot_max": NOMBRE,
    "volume_limite": NOMBRE, "stops_level_points": ENTIER, "freeze_level_points": ENTIER, "mode_calcul": TEXTE,
    "mode_execution": TEXTE, "mode_trading": TEXTE, "remplissage_code": ENTIER, "remplissage": list,
    "ordres_code": ENTIER, "ordres": list, "expiration_code": ENTIER, "expiration": list, "duree_des_ordres": TEXTE,
    "spread_flottant": LOGIQUE, "symbole_personnalise": LOGIQUE,
}
MARGES = {
    "initiale": NOMBRE, "maintien": NOMBRE, "couverte": NOMBRE, "taux_achat": list, "taux_vente": list,
    "achat_1_lot": NOMBRE, "vente_1_lot": NOMBRE, "achat_lot_min": NOMBRE, "vente_lot_min": NOMBRE,
    "valeur_point_achat_1_lot": NOMBRE, "valeur_point_vente_1_lot": NOMBRE,
}
SWAPS = {"mode": TEXTE, "long": NOMBRE, "court": NOMBRE, "jour_triple": ENTIER, "coefficients": dict}
DERNIER_TICK = {"bid": NOMBRE, "ask": NOMBRE, "heure_serveur": TEXTE, "spread_points": ENTIER}
TICKS = {
    "jours_demandes": ENTIER, "jours_lus": ENTIER, "jours_cotes": ENTIER, "jours_incomplets": ENTIER,
    "interrompu": LOGIQUE, "premier_tick_lu": TEXTE, "dernier_tick_lu": TEXTE, "ticks_lus": ENTIER,
    "ticks_retenus": ENTIER, "ticks_sans_bid_ou_ask": ENTIER, "spreads_negatifs": ENTIER, "spreads_nuls": ENTIER,
    "par_heure_serveur": dict, "par_heure_utc": dict, "jours_cotes_par_jour_de_semaine": dict,
    "fenetres_observees": dict, "silences": dict,
}
LIGNE_HEURE = {
    "ticks": ENTIER, "moyen": NOMBRE, "median": NOMBRE, "minimum": NOMBRE, "maximum": NOMBRE, "p95": NOMBRE,
    "heures_cotees": ENTIER, "minutes_cotees": ENTIER, "ticks_par_minute": NOMBRE,
}
PREMIER_TICK = {
    "premiere_barre_sur_le_serveur": TEXTE, "plus_ancien_tick_vu": TEXTE, "premier_mois_vide": TEXTE,
    "mois_sondes": ENTIER, "limite_trouvee": LOGIQUE,
}
TERMINAL = {"build": ENTIER, "connecte": LOGIQUE, "ping_ms": NOMBRE, "algo_trading_autorise": LOGIQUE}
TERMINAL_ECRIT = {**TERMINAL, "serveur_virtuel_metaquotes": LOGIQUE, "memoire_libre_mo": ENTIER}
HORLOGE = {
    "heure_serveur": TEXTE, "heure_gmt": TEXTE, "heure_derniere_cotation": TEXTE, "decalage_brut_s": ENTIER,
    "decalage_mesure_s": ENTIER, "regle": TEXTE, "regle_motif": TEXTE, "decalage_applique_s": ENTIER,
    "regle_confirmee_maintenant": LOGIQUE, "regles_identiques_maintenant": LOGIQUE,
}
JAMAIS_NUL = {"par_heure_serveur", "par_heure_utc", "fenetres_observees", "silences", "coefficients",
              "jours_cotes_par_jour_de_semaine", "connecte", "ticks_retenus"}


PAR_JOUR, PAR_HEURE = dict.fromkeys(CLES_JOURS), dict.fromkeys(CLES_HEURES, LIGNE_HEURE)
INDICE = {
    "statut": TEXTE, "noms_correspondants": {"nom": TEXTE, "mode_trading": TEXTE}, "symbole": TEXTE, "fiche": FICHE,
    "marges": MARGES, "swaps": {**SWAPS, "coefficients": PAR_JOUR}, "seances_cotation": PAR_JOUR, "seances_trading": PAR_JOUR,
    "dernier_tick": DERNIER_TICK, "premier_tick": {**PREMIER_TICK, "precision": TEXTE}, "erreurs": list,
    "ticks": {**TICKS, "unite_des_spreads": TEXTE, "par_heure_serveur": PAR_HEURE, "par_heure_utc": PAR_HEURE,
              "jours_cotes_par_jour_de_semaine": PAR_JOUR, "fenetres_observees": PAR_JOUR,
              "silences": dict.fromkeys(CLES_JOURS, {"debut": TEXTE, "fin": TEXTE, "minutes": NOMBRE})},
}
# tout ce que MesureCompte écrit, et rien d'autre
CONTENU = {
    "format": TEXTE, "version": ENTIER, "a_savoir": TEXTE,
    "parametres": {"indices": TEXTE, "jours": ENTIER, "minutes_max": ENTIER, "mois_sonde": ENTIER},
    "compte": CLES_COMPTE, "terminal": TERMINAL_ECRIT, "horloge": HORLOGE, "indices": {"*": INDICE},
    "indices_mesures": ENTIER, "indices_trouves": ENTIER, "duree_s": NOMBRE, "complet": LOGIQUE,
}


class Controle:
    """Relève tous les défauts de forme avant de conclure, pour un seul message complet."""

    def __init__(self):
        self.defauts: list[str] = []

    def valeur(self, v, attendu, ou: str, nul_permis: bool = True) -> bool:
        if v is None:
            if not nul_permis:
                self.defauts.append(f"{ou} : valeur absente (null), {NOMS_TYPES[attendu]} attendu")
            return False
        if attendu is float:
            bon = isinstance(v, (int, float)) and not isinstance(v, bool)
        elif attendu is int:
            bon = isinstance(v, int) and not isinstance(v, bool)
        else:
            bon = isinstance(v, attendu)
        if not bon:
            apercu = "un nombre écrit entre guillemets" if attendu in (int, float) and isinstance(v, str) else type(v).__name__
            self.defauts.append(f"{ou} : {NOMS_TYPES[attendu]} attendu, trouvé : {apercu}")
        return bon

    def objet(self, parent: dict, cle: str, schema: dict, ou: str) -> dict:
        """Contrôle parent[cle] contre le schéma ; renvoie {} s'il est inutilisable."""
        ici = f"{ou}{cle}"
        if cle not in parent:
            self.defauts.append(f"{ici} : partie absente")
            return {}
        o = parent[cle]
        if not self.valeur(o, dict, ici, nul_permis=False):
            return {}
        for k, t in schema.items():
            if k not in o:
                self.defauts.append(f"{ici}.{k} : champ absent")
            else:
                self.valeur(o[k], t, f"{ici}.{k}", nul_permis=k not in JAMAIS_NUL)
        return o

    def cles(self, o, cles: tuple, ou: str) -> list:
        """Les valeurs de o[k] pour chaque clé attendue (défaut noté si une clé manque)."""
        if not isinstance(o, dict):
            return []
        manque = [k for k in cles if k not in o]
        if manque:
            self.defauts.append(f"{ou} : clés absentes : {', '.join(manque)}")
        return [(k, o[k]) for k in cles if k in o]

    def fenetres(self, o, ou: str) -> None:
        for k, liste in self.cles(o, CLES_JOURS, ou):
            if not self.valeur(liste, list, f"{ou}.{k}", nul_permis=False):
                continue
            for f in liste:
                if not (isinstance(f, list) and len(f) == 2 and all(isinstance(x, str) and minutes(x) is not None for x in f)):
                    self.defauts.append(f"{ou}.{k} : une fenêtre doit être [\"HH:MM\", \"HH:MM\"]")
                    break

    def date(self, v, ou: str) -> None:
        if isinstance(v, str) and lire_date(v) is None:
            self.defauts.append(f"{ou} : date illisible (AAAA-MM-JJTHH:MM:SS attendu)")


def minutes(hhmm: str) -> int | None:
    m = re.fullmatch(r"(\d\d):(\d\d)", hhmm)
    if not m or int(m[2]) > 59 or int(m[1]) * 60 + int(m[2]) > 1440:
        return None
    return int(m[1]) * 60 + int(m[2])


def lire_date(texte) -> dt.datetime | None:
    try:
        return dt.datetime.strptime(texte, "%Y-%m-%dT%H:%M:%S")
    except (TypeError, ValueError):
        return None


def _constante_refusee(nom):
    raise ValueError(f"valeur « {nom} » interdite dans un fichier JSON")


def _sans_doublon(paires: list) -> dict:
    """Une clé écrite deux fois cacherait la première valeur : fichier refusé."""
    d = dict(paires)
    if len(d) != len(paires):
        raise ValueError("un champ est écrit deux fois")
    return d


def lire(chemin: Path) -> dict:
    """Lit et contrôle le fichier. Lève MauvaisFichier ou SecretTrouve."""
    try:
        brut = chemin.read_bytes()
    except OSError as e:
        raise MauvaisFichier(f"impossible de lire le fichier : {e.strerror or e}") from None
    if not brut.strip():
        raise MauvaisFichier("le fichier est vide")
    try:
        texte = brut.decode("utf-16" if brut[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    except UnicodeDecodeError:
        raise MauvaisFichier("le fichier n'est pas un texte UTF-8 (abîmé pendant la copie ?)") from None
    chercher_secrets(texte)
    try:
        d = json.loads(texte, parse_constant=_constante_refusee, object_pairs_hook=_sans_doublon)
    except RecursionError:
        raise MauvaisFichier("le fichier n'est pas un JSON lisible") from None
    except ValueError as e:
        fin = not texte.rstrip().endswith("}")
        cause = "le fichier est tronqué (la fin manque) : le recopier en entier" if fin else f"le JSON est abîmé ({e})"
        raise MauvaisFichier(cause) from None
    if not isinstance(d, dict) or d.get("format") != "ScalpIA_mesure_compte":
        raise MauvaisFichier("ce n'est pas un fichier de MesureCompte (champ « format » absent ou différent)")
    if d.get("version") != 1:
        raise MauvaisFichier("version de format inconnue (ce lecteur connaît la version 1)")
    controler_contenu(d, CONTENU)
    controler_bornes(d)

    c = Controle()
    c.objet(d, "compte", CLES_COMPTE, "")
    c.objet(d, "terminal", TERMINAL, "")
    h = c.objet(d, "horloge", HORLOGE, "")
    for k in ("heure_serveur", "heure_gmt", "heure_derniere_cotation"):
        c.date(h.get(k), f"horloge.{k}")
    for k, t in (("complet", LOGIQUE), ("indices", dict)):
        if k not in d:
            c.defauts.append(f"{k} : champ absent")
        else:
            c.valeur(d[k], t, k, nul_permis=False)
    indices = d.get("indices")
    for nom, x in (indices.items() if isinstance(indices, dict) else ()):
        ou = f"indices.{nom}."
        if not c.valeur(x, dict, f"indices.{nom}", nul_permis=False):
            continue
        if x.get("statut") not in ("trouve", "absent"):
            c.defauts.append(f"{ou}statut : « trouve » ou « absent » attendu")
            continue
        corr = x.get("noms_correspondants")
        if not isinstance(corr, list) or not all(isinstance(n, dict) and isinstance(n.get("nom"), str) for n in corr):
            c.defauts.append(f"{ou}noms_correspondants : liste de noms attendue")
        if not isinstance(x.get("erreurs"), list) or not all(isinstance(e, str) for e in x["erreurs"]):
            c.defauts.append(f"{ou}erreurs : liste de textes attendue")
        if x["statut"] == "absent":
            continue
        c.valeur(x.get("symbole"), TEXTE, f"{ou}symbole", nul_permis=False)
        c.objet(x, "fiche", FICHE, ou)
        c.objet(x, "marges", MARGES, ou)
        s = c.objet(x, "swaps", SWAPS, ou)
        for k, v in c.cles(s.get("coefficients"), CLES_JOURS, f"{ou}swaps.coefficients"):
            c.valeur(v, NOMBRE, f"{ou}swaps.coefficients.{k}")
        if isinstance(s.get("jour_triple"), int) and not 0 <= s["jour_triple"] <= 6:
            c.defauts.append(f"{ou}swaps.jour_triple : un jour de 0 à 6 attendu")
        for k in ("seances_cotation", "seances_trading"):
            if k not in x:
                c.defauts.append(f"{ou}{k} : partie absente")
            elif c.valeur(x[k], dict, f"{ou}{k}", nul_permis=False):
                c.fenetres(x[k], f"{ou}{k}")
        c.objet(x, "dernier_tick", DERNIER_TICK, ou)
        c.objet(x, "premier_tick", PREMIER_TICK, ou)
        t = c.objet(x, "ticks", TICKS, ou)
        for k in ("par_heure_serveur", "par_heure_utc"):
            for heure, ligne in c.cles(t.get(k), CLES_HEURES, f"{ou}ticks.{k}"):
                if ligne is not None:
                    c.objet(t[k], heure, LIGNE_HEURE, f"{ou}ticks.{k}.")
        c.fenetres(t.get("fenetres_observees"), f"{ou}ticks.fenetres_observees")
        for k, liste in c.cles(t.get("silences"), CLES_JOURS, f"{ou}ticks.silences"):
            if not isinstance(liste, list) or not all(
                    isinstance(q, dict) and lire_date(q.get("debut")) and lire_date(q.get("fin"))
                    and isinstance(q.get("minutes"), (int, float)) for q in liste):
                c.defauts.append(f"{ou}ticks.silences.{k} : liste de silences illisible")
    if c.defauts:
        reste = len(c.defauts) - 12
        raise MauvaisFichier("forme inattendue :\n  - " + "\n  - ".join(c.defauts[:12])
                             + (f"\n  - ... et {reste} autres défauts" if reste > 0 else ""))
    return d


# ---------------------------------------------------------------- comparaison
def fr(v) -> str:
    """Nombre ou texte lisible, à la française."""
    if v is None:
        return "inconnu"
    if isinstance(v, bool):
        return "oui" if v else "non"
    if isinstance(v, float):
        return f"{v:.6g}".replace(".", ",") if abs(v) < 1e6 else f"{v:.0f}"
    if isinstance(v, list):
        return ", ".join(f"{a}-{b}" for a, b in v) or "fermé"
    return str(v)


def pareil(a, b, tolerance: float = 1e-9) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tolerance * max(1.0, abs(a), abs(b))
    return a == b


def verdict(ancien, mesure, tolerance: float = 1e-9) -> str:
    if mesure is None:
        return ABSENT
    if ancien is None:
        return NOUVEAU
    return CONFIRME if pareil(ancien, mesure, tolerance) else CONTREDIT


def fenetres_typiques(seances: dict) -> tuple[list, list[str]]:
    """Séance la plus fréquente du lundi au vendredi, et les jours qui s'en écartent."""
    par_jour = {k: tuple(tuple(f) for f in seances[k]) for k in "12345"}
    ouverts = [par_jour[k] for k in "23415" if par_jour[k]]                   # à égalité : mardi à jeudi d'abord
    if not ouverts:
        return [], []
    typique = Counter(ouverts).most_common(1)[0][0]
    ecarts = [f"{JOURS[int(k)]} : {fr([list(f) for f in par_jour[k]])}" for k in "12345" if par_jour[k] != typique]
    return [list(f) for f in typique], ecarts


def comparer_fenetres(ancien: list, mesure: list) -> str:
    if ancien == mesure:
        return CONFIRME
    if len(ancien) == len(mesure) and all(abs(minutes(a[i]) - minutes(b[i])) <= 1
                                          for a, b in zip(ancien, mesure) for i in (0, 1)):
        return CONFIRME + " (à une minute près)"
    return CONTREDIT


def valeur_du_tick(fiche: dict, vp, devise_compte, taux_connu) -> tuple[float | None, float | None, list[str], list[str]]:
    """Valeur d'un point MT5 pour 1 lot, en devise de cotation : (mesurée, utilisable pour le swap, infos, notes).

    `vp` : valeur du point calculée par MT5 (OrderCalcProfit), en devise du compte. point x contrat n'est qu'une formule :
    elle n'est rendue comme mesurée que si vp la confirme. `taux_connu` : unités de la devise de cotation pour une unité
    de la devise du compte, d'après labo/config (None si inconnu)."""
    point, contrat, mode, devise = (fiche[k] for k in ("point", "taille_contrat", "mode_calcul", "devise_profit"))
    formule = round(point * contrat, 10) if point and contrat and mode in MODES_CONTRAT else None
    infos, notes = [], []
    if mode is not None and mode not in MODES_CONTRAT:
        notes.append(f"ATTENTION, mode de calcul {mode} : la valeur d'un point n'y vaut pas forcément point x contrat")
    if not vp:
        notes.append("valeur du tick non mesurée : MT5 n'a pas calculé de gain (OrderCalcProfit)")
        return None, formule, infos, notes
    if not devise or not devise_compte:
        notes.append("valeur du tick non mesurée : devise de l'indice ou du compte inconnue")
        return None, formule, infos, notes
    if devise == devise_compte:
        if formule is None:
            return round(vp, 10), round(vp, 10), infos, notes
        if abs(vp - formule) <= 0.01 * formule:
            return formule, formule, infos, notes          # l'écart n'est que l'arrondi au centime
        notes.append(f"ATTENTION : MT5 compte {fr(float(vp))} par point et par lot, la formule point x contrat donne {fr(formule)}")
        return round(vp, 10), None, infos, notes
    if formule is None:
        notes.append(f"valeur du tick non mesurée : MT5 la donne en {devise_compte} ({fr(float(vp))}), pas en {devise}")
        return None, None, infos, notes
    taux = formule / vp
    infos.append(f"taux de change déduit de la valeur du point : 1 {devise_compte} = {fr(taux)} {devise}"
                 + (f" (attendu environ {fr(float(taux_connu))})" if taux_connu else " (à vérifier : pas de taux connu du projet)"))
    if taux_connu and abs(taux - taux_connu) > 0.10 * taux_connu:
        notes.append(f"ATTENTION : ce taux de change n'est pas plausible, la valeur du point mesurée ({fr(float(vp))} "
                     f"{devise_compte}) ne correspond pas à point x contrat ({fr(formule)} {devise}) : valeur du tick non retenue")
        return None, None, infos, notes
    return formule, formule, infos, notes


def swap_en_devise(mode, valeur, fiche, prix, valeur_tick):
    """Swap par lot et par nuit en devise de cotation, ou None si le mode ne permet pas de le calculer ici.

    `valeur_tick` : valeur d'un point pour 1 lot, en devise de cotation (None si elle n'est pas sûre)."""
    if mode == "SYMBOL_SWAP_MODE_DISABLED":
        return 0.0
    point = fiche.get("point")
    if valeur is None or mode is None:
        return None
    if mode == "SYMBOL_SWAP_MODE_POINTS" and valeur_tick:
        return valeur * valeur_tick
    if mode in ("SYMBOL_SWAP_MODE_INTEREST_CURRENT", "SYMBOL_SWAP_MODE_INTEREST_OPEN") and prix and point and valeur_tick:
        return prix / point * valeur_tick * valeur / 100.0 / 360.0
    if mode == "SYMBOL_SWAP_MODE_CURRENCY_PROFIT":
        return float(valeur)
    if mode == "SYMBOL_SWAP_MODE_CURRENCY_SYMBOL" and fiche.get("devise_base") == fiche.get("devise_profit"):
        return float(valeur)
    if mode == "SYMBOL_SWAP_MODE_CURRENCY_MARGIN" and fiche.get("devise_marge") == fiche.get("devise_profit"):
        return float(valeur)
    return None


def spread_global(ticks: dict) -> dict | None:
    """Moyenne pondérée par les ticks, minimum et maximum, toutes heures confondues."""
    lignes = [l for l in ticks["par_heure_serveur"].values() if l and l["ticks"] and l["moyen"] is not None]
    n = sum(l["ticks"] for l in lignes)
    if not n:
        return None
    minis = [l["minimum"] for l in lignes if l["minimum"] is not None]
    maxis = [l["maximum"] for l in lignes if l["maximum"] is not None]
    return {"ticks": n, "moyen": sum(l["ticks"] * l["moyen"] for l in lignes) / n,
            "minimum": min(minis, default=None), "maximum": max(maxis, default=None)}


def comparer_indice(nom: str, x: dict, ancien: dict, horaires: dict, saison: str,
                    devise_compte: str | None = None) -> dict:
    """Toutes les comparaisons d'un indice. « champs » : ce qui irait dans indices_fusion.json."""
    f, m, s, t = x["fiche"], x["marges"], x["swaps"], x["ticks"]
    prix = x["dernier_tick"]["ask"] or x["dernier_tick"]["bid"]
    point, contrat, vp = f["point"], f["taille_contrat"], m["valeur_point_achat_1_lot"]
    r: dict = {"champs": {}, "notes": [], "infos": []}

    def champ(cle, mesure, tolerance=1e-9, unite=""):
        r["champs"][cle] = {"ancien": ancien.get(cle), "mesure": mesure,
                            "verdict": verdict(ancien.get(cle), mesure, tolerance), "unite": unite}

    champ("symbole_fusion", x["symbole"])
    champ("devise", f["devise_profit"] or None)
    champ("taille_contrat", contrat)
    champ("point", point)
    taux = ((ancien.get("details") or {}).get("taux_de_change_calculateur") or {}).get("unites_de_devise_pour_1_usd")
    mesuree, pour_swap, infos, notes = valeur_du_tick(f, vp, devise_compte, taux if devise_compte == "USD" else None)
    r["infos"] += infos
    r["notes"] += notes
    champ("valeur_tick", mesuree, tolerance=0.01,
          unite=f"{f['devise_profit'] or 'devise de cotation'} par lot et par point MT5")
    champ("lot_min", f["lot_min"] or None, unite="lots")
    champ("pas_lot", f["pas_lot"] or None, unite="lots")
    champ("lot_max", f["lot_max"] or None, unite="lots")
    champ("stops_level", f["stops_level_points"], unite="points MT5")
    for cle, k in (("swap_long", "long"), ("swap_court", "court")):
        v = swap_en_devise(s["mode"], s[k], f, prix, pour_swap)
        champ(cle, None if v is None else round(v, 4), unite="devise de cotation, par lot et par nuit")
        c = r["champs"][cle]
        if c["verdict"] == CONTREDIT and c["ancien"] * c["mesure"] >= 0 and abs(c["ancien"] - c["mesure"]) <= 0.25 * max(
                abs(c["ancien"]), abs(c["mesure"]), 0.1):
            c["verdict"] = CONFIRME + " (proche : le swap change chaque jour)"
        if v is None and s[k] is not None:
            r["notes"].append(f"swap {k} : {fr(s[k])} dans l'unité « {s['mode']} », non converti")
    champ("triple_swap", None if s["jour_triple"] is None or s["mode"] in (None, "SYMBOL_SWAP_MODE_DISABLED")
          else JOURS[s["jour_triple"]])

    # spreads
    g = spread_global(t)
    r["spread"] = g
    annonce, mini = ancien.get("spread_moyen_annonce"), ancien.get("spread_min_annonce")
    if g and annonce:
        ecart = (g["moyen"] - annonce) / annonce
        r["spread_verdict"] = CONFIRME if abs(ecart) <= 0.10 else CONTREDIT
        sens = "plus cher" if ecart > 0 else "moins cher"
        r["infos"].append(f"spread moyen mesuré {fr(g['moyen'])} (annoncé {fr(annonce)}) : {r['spread_verdict']}"
                          + ("" if abs(ecart) <= 0.10 else f", {sens} de {abs(ecart) * 100:.0f} %"))
        r["infos"].append(f"spread minimum mesuré {fr(g['minimum'])} (annoncé {fr(mini)}), maximum {fr(g['maximum'])}")
        pires = sorted(((l["moyen"], int(h)) for h, l in t["par_heure_serveur"].items() if l and l["moyen"] is not None),
                       reverse=True)[:3]
        r["infos"].append("heures les plus chères (heure du serveur) : "
                          + ", ".join(f"{h:02d} h ({fr(v)})" for v, h in pires))
    else:
        r["spread_verdict"] = NOUVEAU if g else ABSENT
        r["infos"].append("spread : " + (f"moyen mesuré {fr(g['moyen'])}" if g else "aucun tick mesuré"))

    # horaires
    typique, ecarts = fenetres_typiques(x["seances_trading"])
    anciennes = horaires.get(saison)
    r["horaires"] = {"mesure": typique, "ancien": anciennes,
                     "verdict": ABSENT if not typique else NOUVEAU if not anciennes else comparer_fenetres(anciennes, typique)}
    r["infos"].append(f"séances de trading ({'été' if saison == 'ete' else 'hiver'} américain, heure du serveur) : "
                      f"{fr(typique)} ; attendu {fr(anciennes)} : {r['horaires']['verdict']}")
    if ecarts:
        r["notes"].append("jours avec un autre horaire : " + " ; ".join(ecarts))
    if t["ticks_retenus"]:
        obs, _ = fenetres_typiques(t["fenetres_observees"])
        r["infos"].append(f"heures où des prix sont vraiment arrivés : {fr(obs)}")

    # marge, levier, valeur du point
    r["levier_effectif"] = None
    if vp and point and prix and m["achat_1_lot"]:
        r["levier_effectif"] = prix / point * vp / m["achat_1_lot"]
        connus = sorted({e.get("levier") for e in (ancien.get("levier_par_entite") or {}).values() if e.get("levier")})
        r["infos"].append(f"levier réel sur cet indice : 1:{r['levier_effectif']:.0f} (annoncés selon l'entité : "
                          f"{', '.join(connus) or 'inconnus'})")
        r["infos"].append(f"marge pour 1 lot : {fr(m['achat_1_lot'])} ; pour le lot minimum : {fr(m['achat_lot_min'])} "
                          f"(devise du compte)")
        r["infos"].append(f"un mouvement de 1,00 sur l'indice vaut {fr(vp / point)} pour 1 lot (devise du compte)")
    if f["stops_level_points"] and point:
        r["infos"].append(f"distance minimale des stops : {fr(f['stops_level_points'] * point)} en prix de l'indice")
    if f["mode_trading"] and f["mode_trading"] != "SYMBOL_TRADE_MODE_FULL":
        r["notes"].append(f"ATTENTION, trading limité sur cet indice : {f['mode_trading']}")
    if f["symbole_personnalise"]:
        r["notes"].append("ATTENTION, symbole personnalisé : ce ne sont pas les prix du courtier")
    if t["interrompu"] or t["jours_incomplets"]:
        r["notes"].append(f"mesure des ticks partielle : {t['jours_lus']} jours lus sur {t['jours_demandes']}, "
                          f"{t['jours_incomplets']} incomplets (relancer le script)")
    p = x["premier_tick"]
    if p["plus_ancien_tick_vu"]:
        r["infos"].append(f"plus ancien tick trouvé : {p['plus_ancien_tick_vu'][:10]}"
                          + (f" (rien en {p['premier_mois_vide']})" if p["limite_trouvee"] and p["premier_mois_vide"] else
                             " (il en existe peut-être de plus anciens)"))
    if len(x["noms_correspondants"]) > 1:
        r["notes"].append("noms voisins chez ce courtier : " + ", ".join(n["nom"] for n in x["noms_correspondants"]))
    r["notes"] += [f"erreur signalée par MT5 : {e}" for e in x["erreurs"][:5]]
    return r


def saison_de(d: dict) -> str:
    q = lire_date(d["horloge"]["heure_gmt"])
    if q is None:
        q = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    return "ete" if bool(heure_ete_us(int((q - dt.datetime(1970, 1, 1)).total_seconds()))) else "hiver"


def afficher(d: dict, comparaisons: dict) -> None:
    c, t, h = d["compte"], d["terminal"], d["horloge"]
    print("COMPTE (sans numéro ni nom)")
    if not t["connecte"]:
        print("  ATTENTION : le terminal n'était PAS connecté. Rien ici ne décrit le compte : se connecter et relancer.")
    print(f"  {fr(c['societe'])}, serveur {fr(c['serveur'])}, type {fr(c['type'])}, devise {fr(c['devise'])}, "
          f"levier 1:{fr(c['levier'])}")
    print(f"  appel de marge {fr(c['appel_de_marge'])}, clôture forcée {fr(c['stop_out'])} ({fr(c['stop_out_mode'])}) ; "
          f"{fr(c['mode_marge'])} ; ordres en attente au plus : {fr(c['ordres_en_attente_max'])}")
    print(f"  trading autorisé : {fr(c['trading_autorise'])}, robots autorisés : {fr(c['experts_autorises'])}, "
          f"ping {fr(t['ping_ms'])} ms")
    if c["societe"] is not None and "fusion" not in c["societe"].lower():
        print("  ATTENTION : la société n'est pas Fusion Markets. Vérifier que MT5 est connecté au bon compte.")
    if c["experts_autorises"] is False:
        print("  ATTENTION : ce compte n'autorise pas les robots.")
    print("HORLOGE")
    if h["decalage_mesure_s"] is None:
        print("  décalage serveur-UTC non mesuré")
    else:
        print(f"  serveur = UTC + {fr(h['decalage_mesure_s'] / 3600)} h ; règle appliquée : {h['regle']}")
        if h["regle"] == "REGLE_NEW_YORK_7" and h["regle_confirmee_maintenant"]:
            suite = (" ; une règle européenne donnerait la même chose aujourd'hui : à revérifier entre les deux changements d'heure"
                     if h["regles_identiques_maintenant"] else "")
            print(f"  « New York + 7 h » : {CONFIRME} pour aujourd'hui{suite}")
        else:
            print(f"  « New York + 7 h » : {CONTREDIT} ; {h['regle_motif']}")
    for nom, x in d["indices"].items():
        print(f"\n{nom}")
        if x["statut"] == "absent":
            print("  ABSENT chez ce courtier (sous ce nom et ses variantes)")
            continue
        r = comparaisons.get(nom)
        if r is None:
            print(f"  symbole {x['symbole']} : indice inconnu de labo/config, pas de comparaison")
            continue
        for v in (CONTREDIT, NOUVEAU, CONFIRME, ABSENT):
            for cle, q in r["champs"].items():
                if not q["verdict"].startswith(v):
                    continue
                u = f" {q['unite']}" if q["unite"] and q["mesure"] is not None else ""
                if v == CONTREDIT:
                    print(f"  {CONTREDIT} {cle} : mesuré {fr(q['mesure'])}{u}, attendu {fr(q['ancien'])}")
                elif v == NOUVEAU:
                    print(f"  nouveau   {cle} : {fr(q['mesure'])}{u}")
                elif v == CONFIRME and q["verdict"] != CONFIRME:
                    print(f"  {q['verdict']} {cle} : mesuré {fr(q['mesure'])}, attendu {fr(q['ancien'])}")
            groupes = [cle for cle, q in r["champs"].items() if q["verdict"] == v]
            if groupes and v in (CONFIRME, ABSENT):
                print(f"  {v} : {', '.join(groupes)}")
        for i in r["infos"]:
            print(f"  - {i}")
        for n in r["notes"]:
            print(f"  ! {n}")
    trouves = [n for n, x in d["indices"].items() if x["statut"] == "trouve"]
    contredits = [n for n, r in comparaisons.items()
                  if CONTREDIT in [r["spread_verdict"], r["horaires"]["verdict"]] + [q["verdict"] for q in r["champs"].values()]]
    print(f"\nBILAN : {len(trouves)} indices trouvés sur {len(d['indices'])} ; au moins une contradiction pour : "
          f"{', '.join(contredits) or 'aucun'}")
    if not d["complet"]:
        print("ATTENTION : le script a été arrêté avant la fin, il manque des indices.")


# ---------------------------------------------------------------- fichiers proposés
def proposer(d: dict, comparaisons: dict, indices: dict, horaires: dict, saison: str) -> dict[str, dict]:
    origine = {"source": "MesureCompte.mq5", "mesure_le_utc": d["horloge"]["heure_gmt"], "serveur": d["compte"]["serveur"],
               "type_de_compte": d["compte"]["type"], "terminal_connecte": d["terminal"]["connecte"],
               "script_termine": d["complet"],
               "statut": "PROPOSITION : à relire avant de remplacer un fichier de labo/config"}
    ind = copy.deepcopy(indices)
    hor = copy.deepcopy(horaires)
    ind = {"_mesure": origine, **ind}
    hor = {"_mesure": {**origine, "saison_mesuree": saison,
                       "regle": "seule la saison mesurée est remplacée ; l'autre garde les horaires publiés"}, **hor}
    spreads: dict = {"_mesure": origine,
                     "_note": "Spreads en prix de l'indice, sur les ticks gardés par le courtier. Moyennes par tick (pas par "
                              "seconde). heure_serveur : heure du serveur MT5 ; heure_utc : convertie avec la règle indiquée.",
                     "regle_heure": d["horloge"]["regle"], "indices": {}}
    for nom, r in comparaisons.items():
        x = d["indices"][nom]
        cible = ind["indices"][nom]
        for cle, q in r["champs"].items():
            if q["mesure"] is not None:
                cible[cle] = q["mesure"]
        cible["mesure"] = {"champs": r["champs"], "levier_effectif": r["levier_effectif"], "fiche": x["fiche"],
                           "marges": x["marges"], "swaps": x["swaps"]}
        change = r["horaires"]["verdict"] in (CONTREDIT, NOUVEAU)
        if change:
            hor["indices"].setdefault(nom, {})[saison] = r["horaires"]["mesure"]
        hor["_mesure"].setdefault("verdicts", {})[nom] = r["horaires"]["verdict"]
        hor["_mesure"].setdefault("seances_par_jour", {})[nom] = {JOURS[int(k)]: v for k, v in x["seances_trading"].items()}
        t = x["ticks"]
        spreads["indices"][nom] = {
            "symbole": x["symbole"], "spread_annonce": indices["indices"][nom].get("spread_moyen_annonce"),
            "ensemble": r["spread"], "jours_cotes": t["jours_cotes"], "premier_tick": t["premier_tick_lu"],
            "dernier_tick": t["dernier_tick_lu"], "partiel": bool(t["interrompu"] or t["jours_incomplets"]),
            "heure_serveur": t["par_heure_serveur"], "heure_utc": t["par_heure_utc"]}
    return {"indices_fusion.mesure.json": ind, "horaires_fusion.mesure.json": hor, "spreads_par_heure.mesure.json": spreads}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Compare la mesure du compte MT5 aux réglages du projet.")
    p.add_argument("fichier", type=Path, help="ScalpIA_mesure_compte.json")
    p.add_argument("--ecrire", type=Path, metavar="DOSSIER", help="écrire les fichiers proposés dans ce dossier")
    a = p.parse_args(argv)
    if a.ecrire and (a.ecrire.resolve() == CONFIG.resolve() or CONFIG.resolve() in a.ecrire.resolve().parents):
        print("ERREUR : --ecrire refuse labo/config (choisir un autre dossier).", file=sys.stderr)
        return 2
    try:
        d = lire(a.fichier)
    except SecretTrouve as e:
        print(f"REFUSÉ : {e}.\nLe fichier n'a pas été utilisé. Ne pas l'envoyer ; relancer MesureCompte, qui n'écrit aucun "
              f"renseignement personnel.", file=sys.stderr)
        return 3
    except MauvaisFichier as e:
        print(f"ERREUR dans {a.fichier.name} : {e}", file=sys.stderr)
        return 1
    indices = json.loads((CONFIG / "indices_fusion.json").read_text(encoding="utf-8"))
    horaires = json.loads((CONFIG / "horaires_fusion.json").read_text(encoding="utf-8"))
    saison = saison_de(d)
    comparaisons = {n: comparer_indice(n, x, indices["indices"][n], horaires["indices"].get(n, {}), saison, d["compte"]["devise"])
                    for n, x in d["indices"].items() if x["statut"] == "trouve" and n in indices["indices"]}
    afficher(d, comparaisons)
    if a.ecrire:
        try:
            a.ecrire.mkdir(parents=True, exist_ok=True)
            for nom, contenu in proposer(d, comparaisons, indices, horaires, saison).items():
                (a.ecrire / nom).write_text(json.dumps(contenu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                print(f"écrit : {a.ecrire / nom}")
        except OSError as e:
            print(f"ERREUR : écriture impossible dans {a.ecrire} : {e.strerror or e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
