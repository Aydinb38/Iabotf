#!/usr/bin/env python3
"""Importe les ticks écrits par outils/mt5/ExporterTicks.mq5 et les range au format brut du laboratoire.

    python3 outils/mt5/importer_ticks_mt5.py <dossier ScalpIA_ticks/SYMBOLE> --sortie <dossier> [options]

Options : --regle new_york_7 | europe_est | fixe:SECONDES   règle heure du serveur -> UTC (défaut new_york_7)
          --nom CA60       nom du symbole dans le laboratoire (défaut : celui du fichier _info.json)
          --prefixe Fusion début du nom des archives (défaut Fusion)
          --s1             fabrique aussi la couche à une seconde (labo/donnees/convertir.py), sauf en zone scellée
          --forcer         continue malgré une règle d'heure contredite par le _info.json

Ce que fait le programme :
 1. l'heure UTC est RECALCULÉE à partir du temps brut du serveur (colonne temps_ms_serveur, seule donnée exacte) avec
    la règle demandée, puis comparée à la colonne temps_ms_utc et au décalage mesuré par le script (_info.json) ;
 2. les ticks sont rangés par mois civil UTC, triés (tri stable, comme le laboratoire), comptés et contrôlés ;
 3. chaque mois est écrit dans <sortie>/brut/<NOM>/<Préfixe>_<NOM>_<AAAA>_<MM>.zip, au format des archives Exness que
    lit labo.donnees.exness.lire_zip ; un mois de la zone scellée va dans <sortie>/scelle/brut/<NOM>/ ;
 4. un résumé est écrit dans <sortie>/brut/<NOM>/resume_import.json (des comptes et des dates, aucun prix).

Rien n'est retiré en silence : seuls les ticks sans prix (bid ou ask <= 0) et ceux qui ne changent ni le bid ni l'ask
(drapeaux « dernier prix » ou « volume » seuls) sont écartés, et comptés. Les doublons et les spreads nuls ou négatifs
sont comptés et GARDÉS : labo/donnees/convertir.py les retire lui-même, comme pour les autres sources.

Le dossier donnees/ du projet est refusé comme sortie : c'est au chef de projet d'y ranger le résultat.
Codes de retour : 0 = importé ; 1 = données refusées ou mal formées ; 2 = mauvais usage.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from outils import scelle  # noqa: E402
from outils.temps import heure_ete_ue, heure_ete_us  # noqa: E402

ENTETE = "temps_ms_utc,temps_ms_serveur,bid,ask,drapeaux"
COLONNES = np.dtype([("utc", "i8"), ("serveur", "i8"), ("bid", "f8"), ("ask", "f8"), ("drapeaux", "i8")])
BID_OU_ASK, DERNIER_OU_VOLUME = 2 | 4, 8 | 16
H = 3600
NOM_PERMIS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")          # commence par une lettre ou un chiffre : ni « .. », ni « -x »
REGLES = {"new_york_7": "REGLE_NEW_YORK_7", "europe_est": "REGLE_EUROPE_EST", "fixe": "REGLE_FIXE"}


class Refus(Exception):
    """Données refusées ou mal formées (code 1)."""


# ---------------------------------------------------------------- heure
def lire_regle(texte: str) -> tuple[str, int]:
    if texte in ("new_york_7", "europe_est"):
        return texte, 0
    m = re.fullmatch(r"fixe:(-?\d{1,5})", texte)
    if m and abs(int(m[1])) <= 14 * H:
        return "fixe", int(m[1])
    raise argparse.ArgumentTypeError("new_york_7, europe_est ou fixe:SECONDES attendu (au plus 14 heures)")


def regle_du_mois(signature: str) -> tuple[str, int] | None:
    """Règle d'un fichier CSV, telle qu'ExporterTicks l'écrit pour chaque mois ; None si elle est inconnue."""
    for nom in ("new_york_7", "europe_est"):
        if signature == REGLES[nom]:
            return nom, 0
    m = re.fullmatch(r"REGLE_FIXE_(-?\d{1,5})", signature)
    return ("fixe", int(m[1])) if m else None


def decalage_a_utc(utc_s: np.ndarray, regle: tuple[str, int]) -> np.ndarray:
    """Décalage serveur - UTC (secondes) à des instants UTC."""
    nom, fixe = regle
    if nom == "fixe":
        return np.full(np.shape(utc_s), fixe, dtype=np.int64)
    ete = heure_ete_us(utc_s) if nom == "new_york_7" else heure_ete_ue(utc_s)
    return np.where(ete, 3 * H, 2 * H).astype(np.int64)


def vers_utc_ms(serveur_ms: np.ndarray, regle: tuple[str, int]) -> np.ndarray:
    """Heure du serveur -> UTC (ms). Pendant l'heure doublée du retour à l'heure d'hiver (un dimanche matin), la première
    des deux heures est choisie, comme dans ExporterTicks.mq5."""
    t = np.asarray(serveur_ms, dtype=np.int64)
    if regle[0] == "fixe":
        return t - regle[1] * 1000
    ete = decalage_a_utc(t // 1000 - 3 * H, regle) == 3 * H
    return np.where(ete, t - 3 * H * 1000, t - 2 * H * 1000)


# ---------------------------------------------------------------- lecture
def lire_date(texte) -> dt.datetime | None:
    try:
        return dt.datetime.strptime(texte, "%Y-%m-%dT%H:%M:%S")
    except (TypeError, ValueError):
        return None


def entier(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def mois_valide(m) -> bool:
    return (isinstance(m, dict) and all(isinstance(m.get(k), str) for k in ("mois", "etat", "regle"))
            and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", m["mois"]) is not None
            and all(entier(m.get(k)) and m[k] >= 0 for k in ("ticks", "octets"))
            and all(isinstance(m.get(k), list) and all(isinstance(j, str) for j in m[k]) for k in ("jours_vides", "jours_en_erreur")))


def lire_info(dossier: Path) -> dict:
    fichiers = sorted(dossier.glob("*_info.json"))
    if len(fichiers) != 1:
        raise Refus(f"{len(fichiers)} fichier(s) _info.json dans {dossier} (un seul attendu, écrit par ExporterTicks)")
    try:
        info = json.loads(fichiers[0].read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise Refus(f"{fichiers[0].name} illisible ou tronqué ({e})") from None
    if not isinstance(info, dict) or info.get("format") != "ScalpIA_ticks" or info.get("version") != 1:
        raise Refus(f"{fichiers[0].name} n'est pas un compte rendu d'ExporterTicks (format ScalpIA_ticks, version 1)")
    h = info.get("heure")
    champs = {
        "symbole": isinstance(info.get("symbole"), str),
        "nom_de_fichier": isinstance(info.get("nom_de_fichier"), str)
                          and re.fullmatch(r"[A-Za-z0-9._-]+", info["nom_de_fichier"]) is not None,
        "decimales": entier(info.get("decimales")) and 0 <= info["decimales"] <= 8,
        "complet": isinstance(info.get("complet"), bool),
        "cree_utc": "cree_utc" in info and (info["cree_utc"] is None or lire_date(info["cree_utc"]) is not None),
        "heure.regle": isinstance(h, dict) and isinstance(h.get("regle"), str),
        "heure.decalage_mesure_s": isinstance(h, dict) and "decalage_mesure_s" in h
                                   and (h["decalage_mesure_s"] is None or entier(h["decalage_mesure_s"])),
        "mois": isinstance(info.get("mois"), list) and all(mois_valide(m) for m in info["mois"]),
        "serveur": isinstance(info.get("serveur"), str),
    }
    faux = [k for k, bon in champs.items() if not bon]
    if faux:
        raise Refus(f"{fichiers[0].name} : champ absent ou de mauvais type : {', '.join(faux)}")
    if re.search(r"\d{6,}", info["serveur"]):
        raise Refus(f"{fichiers[0].name} : le champ « serveur » contient une longue suite de chiffres (numéro de compte ?)")
    return info


def lire_csv(chemin: Path) -> tuple[np.ndarray, int]:
    """Lit un CSV d'ExporterTicks. Renvoie (lignes, nombre de lignes rejetées)."""
    with open(chemin, encoding="utf-8-sig", errors="replace") as f:
        entete = f.readline().strip()
        if entete != ENTETE:
            raise Refus(f"{chemin.name} : première ligne inattendue (« {ENTETE} » attendu)")
        debut = f.tell()
        if not f.readline().strip():             # en-tête seule : aucun tick (loadtxt afficherait un avertissement technique)
            return np.zeros(0, dtype=COLONNES), 0
        f.seek(debut)
        try:
            x = np.loadtxt(f, delimiter=",", dtype=COLONNES, comments=None, ndmin=1)
            rejets = 0
        except ValueError:                       # au moins une ligne abîmée : lecture ligne à ligne, plus lente
            f.seek(0)
            f.readline()
            bonnes, rejets = [], 0
            for ligne in f:
                c = ligne.strip().split(",")
                try:
                    if len(c) != 5:
                        raise ValueError
                    bonnes.append((int(c[0]), int(c[1]), float(c[2]), float(c[3]), int(c[4])))
                except (ValueError, OverflowError):
                    rejets += bool(ligne.strip())
            x = np.array(bonnes, dtype=COLONNES)
    # une dernière ligne coupée peut rester lisible (« 6 » au lieu de « 64 », prix raccourci) : elle ne finit pas par LF
    with open(chemin, "rb") as f:
        f.seek(-1, 2)
        if f.read(1) != b"\n" and x.size:
            x, rejets = x[:-1], rejets + 1
    return x, rejets


# ---------------------------------------------------------------- écriture au format brut du laboratoire
def ecrire_zip(chemin: Path, sym: str, t: np.ndarray, bid: np.ndarray, ask: np.ndarray, decimales: int) -> None:
    """Même format que les archives Exness : "source","SYMBOLE","AAAA-MM-JJ HH:MM:SS.mmmZ",bid,ask."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    provisoire = chemin.with_suffix(".tmp")
    debut = f'"fusion","{sym}","'
    with zipfile.ZipFile(provisoire, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        with z.open(chemin.stem + ".csv", "w", force_zip64=True) as f:
            f.write(b'"Fusion","Symbol","Timestamp","Bid","Ask"\r\n')
            for i in range(0, t.size, 200_000):
                q = slice(i, i + 200_000)
                dates = np.datetime_as_string(t[q].astype("datetime64[ms]"), unit="ms").tolist()
                f.write("".join(f'{debut}{d[:10]} {d[11:]}Z",{b:.{decimales}f},{a:.{decimales}f}\r\n'
                                for d, b, a in zip(dates, bid[q].tolist(), ask[q].tolist())).encode("ascii"))
    provisoire.replace(chemin)


def relire_et_comparer(chemin: Path, t, bid, ask) -> None:
    """Relit l'archive avec le lecteur du laboratoire : chaque tick doit être identique à ce qui a été écrit."""
    from labo.donnees.exness import lire_zip
    t2, b2, a2, rejets = lire_zip(chemin)
    if rejets != 1 or not (np.array_equal(t, t2) and np.array_equal(bid, b2) and np.array_equal(ask, a2)):
        raise Refus(f"{chemin.name} : la relecture par labo.donnees.exness ne redonne pas les mêmes ticks")


def faire_s1(chemin: Path, sortie: Path, nom: str, am: tuple[int, int]) -> dict | None:
    """Couche à une seconde d'un mois, faite par le laboratoire. None si son filtre ne garde aucun tick : dans ce cas
    convertir_mois n'écrit aucune couche et rend un contrôle « vide » (son fichier .json reste à côté)."""
    from labo.donnees.convertir import convertir_mois
    npz = sortie / "s1" / nom / f"{am[0]}_{am[1]:02d}.npz"
    for f in (npz, npz.with_suffix(".json")):              # reste d'un import précédent
        f.unlink(missing_ok=True)
    try:
        q = convertir_mois(chemin, npz, source="fusion")
    except (IndexError, ValueError) as e:
        vide = False
        if npz.exists():
            with np.load(npz) as z:
                vide = z["sec"].size == 0
            npz.unlink()
        if not vide:
            raise Refus(f"{chemin.name} : la couche à une seconde n'a pas pu être faite ({e})") from None
        return None
    if q.get("vide"):
        npz.unlink(missing_ok=True)
        return None
    return {"fichier": str(npz.relative_to(sortie)), "secondes": q["secondes"], "ticks_gardes": q["ticks_gardes"],
            "pics_retires": q["pics_retires"]}


# ---------------------------------------------------------------- import
def debut_mois_ms(am: tuple[int, int]) -> int:
    return (dt.date(am[0], am[1], 1) - dt.date(1970, 1, 1)).days * 86_400_000


def mois_suivant(am: tuple[int, int]) -> tuple[int, int]:
    return (am[0] + 1, 1) if am[1] == 12 else (am[0], am[1] + 1)


def iso(ms) -> str:
    return dt.datetime.fromtimestamp(int(ms) / 1000, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def verifier_regle(info: dict, regle: tuple[str, int]) -> list[str]:
    """Contradictions entre la règle demandée et ce que le script a mesuré ou appliqué."""
    h, problemes = info["heure"], []
    if h["regle"] != REGLES[regle[0]] or (regle[0] == "fixe" and h.get("decalage_fixe_s") != regle[1]):
        problemes.append(f"ExporterTicks a appliqué {h['regle']}, l'import demande {REGLES[regle[0]]}")
    mesure = h.get("decalage_mesure_s")
    if mesure is not None and info["cree_utc"] is not None:
        quand = lire_date(info["cree_utc"])
        attendu = int(decalage_a_utc(np.array([int((quand - dt.datetime(1970, 1, 1)).total_seconds())]), regle)[0])
        if mesure != attendu:
            problemes.append(f"le jour de l'export, le serveur était à UTC {mesure:+d} s ; la règle demandée donne {attendu:+d} s")
    return problemes


def importer(dossier: Path, sortie: Path, regle=("new_york_7", 0), nom: str | None = None, prefixe: str = "Fusion",
             s1: bool = False, forcer: bool = False, dire=print) -> dict:
    info = lire_info(dossier)
    base = info["nom_de_fichier"]
    nom = nom or base.lstrip("._-")                       # « #NAS100 » devient « _NAS100 » dans l'export
    for v in (nom, prefixe):
        if not NOM_PERMIS.fullmatch(v):
            raise Refus(f"nom de symbole ou préfixe inutilisable : « {v} » (choisir --nom)")
    avertissements: list[str] = []

    def avertir(m):
        avertissements.append(m)
        dire(f"  ATTENTION : {m}")

    contradictions = verifier_regle(info, regle)
    if contradictions and not forcer:
        raise Refus("règle d'heure contredite : " + " ; ".join(contradictions)
                    + ". Vérifier l'heure du serveur, choisir --regle, ou --forcer en connaissance de cause")
    for m in contradictions:
        avertir(m)
    if info["heure"].get("decalage_mesure_s") is None:
        avertir("le décalage du serveur n'a pas été mesuré pendant l'export : la règle d'heure n'est pas vérifiée")
    if not info.get("complet"):
        avertir("l'export a été arrêté avant la fin")

    fichiers = {}
    for f in sorted(dossier.glob("*.csv")):
        m = re.fullmatch(re.escape(base) + r"_(\d{4})_(\d\d)\.csv", f.name)
        if m and 1 <= int(m[2]) <= 12:
            fichiers[(int(m[1]), int(m[2]))] = f
        else:
            avertir(f"fichier ignoré (nom inattendu) : {f.name}")
    if not fichiers:
        raise Refus(f"aucun fichier {base}_AAAA_MM.csv dans {dossier}")
    annonces = {m["mois"]: m for m in info["mois"]}
    for cle, m in annonces.items():
        if m["octets"] > 0 and cle not in {f"{a:04d}-{b:02d}" for a, b in fichiers}:
            raise Refus(f"le mois {cle} est annoncé dans _info.json mais son fichier CSV manque (copie incomplète ?)")

    limite_scelle = scelle.debut_scelle() * 1000
    deux_regles = len({m["regle"] for m in info["mois"] if m["octets"] > 0}) > 1
    if deux_regles:
        avertir("les fichiers mensuels n'ont pas tous la même règle d'heure (la règle a changé et un ancien fichier a été "
                "gardé) : à la jonction, les ticks en double sont écartés, mais il peut manquer une heure")
    fin_precedente = None                                 # plus grand temps serveur du mois précédent
    attente: dict[tuple[int, int], list[np.ndarray]] = {}     # mois UTC -> morceaux (colonnes : t, bid, ask)
    resume_mois: list[dict] = []
    total = {"lignes_lues": 0, "lignes_rejetees": 0, "sans_prix": 0, "sans_bid_ni_ask": 0, "reculs_serveur": 0,
             "utc_different_du_fichier": 0, "deja_dans_le_mois_precedent": 0}

    def ecrire(am):
        morceaux = attente.pop(am)
        t = np.concatenate([m[0] for m in morceaux])
        bid = np.concatenate([m[1] for m in morceaux])
        ask = np.concatenate([m[2] for m in morceaux])
        reculs = int((np.diff(t) < 0).sum())
        if reculs:
            o = np.argsort(t, kind="stable")
            t, bid, ask = t[o], bid[o], ask[o]
        doublons = int(((np.diff(t) == 0) & (np.diff(bid) == 0) & (np.diff(ask) == 0)).sum())
        ecart = ask - bid
        en_scelle = debut_mois_ms(am) >= limite_scelle
        # comme pour les autres sources, le mois à cheval sur le début de la zone scellée reste entier dans brut/ :
        # labo.donnees.acces.lire_ticks et charger_s1 s'arrêtent à la frontière tant que la zone est verrouillée
        apres = 0 if en_scelle else int((t >= limite_scelle).sum())
        chemin = (sortie / "scelle" / "brut" if en_scelle else sortie / "brut") / nom / f"{prefixe}_{nom}_{am[0]}_{am[1]:02d}.zip"
        ecrire_zip(chemin, nom, t, bid, ask, info["decimales"])
        relire_et_comparer(chemin, t, bid, ask)
        m = {"mois": f"{am[0]:04d}-{am[1]:02d}", "zone_scellee": en_scelle, "fichier": str(chemin.relative_to(sortie)),
             "ticks": int(t.size), "premier": iso(t[0]), "dernier": iso(t[-1]), "hors_ordre": reculs,
             "doublons_exacts": doublons, "spreads_nuls": int((ecart == 0).sum()), "spreads_negatifs": int((ecart < 0).sum()),
             "ticks_apres_le_debut_de_la_zone_scellee": apres,
             "etat_de_l_export": annonces.get(f"{am[0]:04d}-{am[1]:02d}", {}).get("etat", "non annoncé")}
        if apres:
            avertir(f"{m['mois']} : ce mois contient {apres} ticks de la zone scellée (la première journée de séance scellée "
                    f"commence le {iso(limite_scelle)}). Ne le lire que par labo.donnees.acces, qui s'arrête à la frontière")
        if s1 and not en_scelle:
            m["s1"] = faire_s1(chemin, sortie, nom, am)
            if m["s1"] is None:
                avertir(f"{m['mois']} : aucun tick utilisable d'après le filtre du laboratoire (spreads tous nuls ou négatifs ?) : "
                        f"pas de couche à une seconde pour ce mois")
        resume_mois.append(m)
        dire(f"  {m['mois']} : {m['ticks']} ticks, hors ordre {reculs}, doublons {doublons}, spreads nuls {m['spreads_nuls']}, "
             f"négatifs {m['spreads_negatifs']}{', ZONE SCELLÉE' if en_scelle else ''}")

    for am, chemin in fichiers.items():
        cle = f"{am[0]:04d}-{am[1]:02d}"
        x, rejets = lire_csv(chemin)
        annonce = annonces.get(cle)
        if annonce is None:
            avertir(f"{chemin.name} n'est pas cité par _info.json (reste d'un export précédent ?)")
        elif annonce["etat"] in ("incomplet", "ancien_garde"):
            avertir(f"{cle} : export « {annonce['etat']} », des ticks peuvent manquer (relancer ExporterTicks)")
        if annonce and annonce["jours_vides"]:
            jours = annonce["jours_vides"]
            avertir(f"{cle} : {len(jours)} jour(s) de semaine sans aucun tick (jour férié, ou ticks manquants : relancer "
                    f"ExporterTicks) : {', '.join(jours)}")
        if annonce and chemin.stat().st_size != annonce["octets"]:
            raise Refus(f"{chemin.name} : {chemin.stat().st_size} octets, {annonce['octets']} annoncés (copie tronquée ?)")
        if annonce and annonce["etat"] != "ancien_garde" and x.size + rejets != annonce["ticks"]:
            raise Refus(f"{chemin.name} : {x.size + rejets} lignes, {annonce['ticks']} annoncées")
        if rejets:
            avertir(f"{chemin.name} : {rejets} ligne(s) illisible(s) écartée(s)")
        if x.size == 0:
            avertir(f"{cle} : aucun tick dans le fichier")
            continue
        total["lignes_lues"] += int(x.size)
        total["lignes_rejetees"] += rejets
        total["reculs_serveur"] += int((np.diff(x["serveur"]) < 0).sum())
        regle_fichier = regle_du_mois(annonce["regle"]) if annonce else None
        if regle_fichier is None:
            avertir(f"{chemin.name} : règle d'heure du fichier inconnue, sa colonne UTC n'est pas contrôlée")
        else:
            faux = int((vers_utc_ms(x["serveur"], regle_fichier) != x["utc"]).sum())
            if faux:
                raise Refus(f"{chemin.name} : l'heure UTC recalculée diffère de celle du fichier sur {faux} ticks alors que "
                            f"la règle est la même (fichier modifié, ou erreur dans un des deux programmes)")
        maxi = int(x["serveur"].max())
        if deux_regles and fin_precedente is not None:
            deja = x["serveur"] <= fin_precedente
            total["deja_dans_le_mois_precedent"] += int(deja.sum())
            x = x[~deja]
        fin_precedente = maxi if fin_precedente is None else max(maxi, fin_precedente)
        utc = vers_utc_ms(x["serveur"], regle)
        total["utc_different_du_fichier"] += int((utc != x["utc"]).sum())
        prix = np.isfinite(x["bid"]) & np.isfinite(x["ask"]) & (x["bid"] > 0) & (x["ask"] > 0)
        cotation = ~(((x["drapeaux"] & BID_OU_ASK) == 0) & ((x["drapeaux"] & DERNIER_OU_VOLUME) != 0))
        total["sans_prix"] += int((~prix).sum())
        total["sans_bid_ni_ask"] += int((prix & ~cotation).sum())
        g = prix & cotation
        utc, bid, ask = utc[g], x["bid"][g], x["ask"][g]
        mois = utc.astype("datetime64[ms]").astype("datetime64[M]").astype(np.int64)
        for q in np.unique(mois):
            k = mois == q
            attente.setdefault((1970 + int(q) // 12, int(q) % 12 + 1), []).append((utc[k], bid[k], ask[k]))
        # le changement de règle ne déplace un tick que de quelques heures : les mois d'avant celui-ci sont finis
        for fini in sorted(k for k in attente if k < am):
            ecrire(fini)
    for reste in sorted(attente):
        ecrire(reste)
    if not resume_mois:
        raise Refus("aucun tick utilisable")

    presents = [tuple(map(int, m["mois"].split("-"))) for m in resume_mois]
    manquants, am = [], presents[0]
    while am < presents[-1]:
        if am not in presents:
            manquants.append(f"{am[0]:04d}-{am[1]:02d}")
        am = mois_suivant(am)
    if manquants:
        avertir(f"mois sans aucun tick au milieu de la période : {', '.join(manquants)}")
    if total["utc_different_du_fichier"]:
        avertir(f"{total['utc_different_du_fichier']} ticks n'ont pas la même heure UTC que dans le fichier (règle différente)")
    vides = {m["mois"]: m["jours_vides"] for m in info["mois"] if m["jours_vides"] and m["ticks"] > 0}
    heure = {k: info["heure"].get(k) for k in ("regle", "decalage_fixe_s", "motif", "decalage_mesure_s", "decalage_brut_s")}
    resume = {"format": "ScalpIA_import_ticks", "version": 1, "symbole_courtier": info["symbole"], "nom": nom,
              "source": "fusion", "serveur": info.get("serveur"), "regle_heure": {"nom": regle[0], "decalage_fixe_s": regle[1] or None},
              "regle_de_l_export": heure, "decimales": info["decimales"],
              "ticks_ecrits": sum(m["ticks"] for m in resume_mois), **total, "mois": resume_mois,
              "mois_manquants": manquants, "jours_de_semaine_sans_tick": vides, "avertissements": avertissements,
              "relecture": "chaque archive a été relue par labo.donnees.exness.lire_zip : ticks identiques"}
    ch = sortie / "brut" / nom / "resume_import.json"
    ch.parent.mkdir(parents=True, exist_ok=True)
    ch.write_text(json.dumps(resume, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    dire(f"  résumé : {ch}")
    return resume


def sortie_permise(sortie: Path) -> bool:
    """Refuse donnees/ (et ce vers quoi pointent ses sous-dossiers)."""
    s = sortie.resolve()
    donnees = RACINE / "donnees"
    interdits = [donnees.resolve()] + ([p.resolve() for p in donnees.iterdir() if p.is_dir()] if donnees.is_dir() else [])
    return not any(s == i or i in s.parents for i in interdits)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Importe les ticks d'ExporterTicks.mq5 au format brut du laboratoire.")
    p.add_argument("dossier", type=Path, help="dossier ScalpIA_ticks/<SYMBOLE> copié depuis MQL5/Files")
    p.add_argument("--sortie", type=Path, required=True)
    p.add_argument("--regle", type=lire_regle, default=("new_york_7", 0))
    p.add_argument("--nom")
    p.add_argument("--prefixe", default="Fusion")
    p.add_argument("--s1", action="store_true")
    p.add_argument("--forcer", action="store_true")
    a = p.parse_args(argv)
    for v in (a.nom, a.prefixe):
        if v is not None and not NOM_PERMIS.fullmatch(v):
            print(f"ERREUR : nom refusé : {v!r} (lettres, chiffres, . _ - ; le premier signe est une lettre ou un chiffre)", file=sys.stderr)
            return 2
    if not a.dossier.is_dir():
        print(f"ERREUR : dossier introuvable : {a.dossier}", file=sys.stderr)
        return 2
    if not sortie_permise(a.sortie):
        print("ERREUR : le dossier donnees/ du projet est refusé comme sortie.", file=sys.stderr)
        return 2
    print(f"Import de {a.dossier}")
    try:
        r = importer(a.dossier, a.sortie, a.regle, a.nom, a.prefixe, a.s1, a.forcer)
    except Refus as e:
        print(f"ERREUR : {e}.\nImport non terminé : ne pas utiliser ce qui a pu être écrit dans {a.sortie}.", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"ERREUR : lecture ou écriture impossible : {e}", file=sys.stderr)
        return 1
    print(f"FINI : {r['ticks_ecrits']} ticks, {len(r['mois'])} mois, {len(r['avertissements'])} avertissement(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
