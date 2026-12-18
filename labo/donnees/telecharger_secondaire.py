"""Téléchargeur poli des sources SECONDAIRES (contrôle de concordance avec l'archive Exness).

Sources prises en charge (détail, essais réels et limites : docs/recherche/sources_donnees.md) :

  histdata  HistData.com — ticks bid/ask (un zip par mois) et barres 1 minute sur le bid
            (un zip par année passée, un zip par mois pour l'année en cours).
            9 indices : SPXUSD NSXUSD GRXEUR UKXGBP FRXEUR ETXEUR AUXAUD JPXJPY HKXHKD
            (pas de Dow Jones : UDXUSD est l'indice du dollar).

Usage :
    python -m labo.donnees.telecharger_secondaire histdata NSXUSD --type m1 --debut 2024-01 --fin 2024-12
    python -m labo.donnees.telecharger_secondaire histdata NSXUSD --type ticks --debut 2023-06 --fin 2023-06
    python -m labo.donnees.telecharger_secondaire etat

Règles de politesse (ne pas les retirer) :
  * UNE requête à la fois, avec une pause minimale entre deux requêtes vers le même site ;
  * identité honnête (pas de faux navigateur), aucun compte, aucune clé, aucun proxy ;
  * un refus ou une limite du site (HTTP 401, 403, 407, 429, 503) ARRÊTE le programme : on n'insiste pas ;
  * reprise : un fichier déjà présent avec sa fiche .json est sauté ;
  * les mois de la zone scellée (labo/config/decoupage.json) sont refusés.

Fichiers écrits :
    donnees/secondaire/histdata/<SYMBOLE>/<SYMBOLE>_<T|M1>_<AAAAMM|AAAA>.zip   archive telle que reçue
    donnees/secondaire/histdata/<SYMBOLE>/<...>.json                           fiche (URL, date, taille, SHA-256)
    donnees/secondaire/_journal/requetes.jsonl                                 une ligne par requête réseau
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / "donnees" / "secondaire"
JOURNAL = DOSSIER / "_journal" / "requetes.jsonl"
DECOUPAGE = RACINE / "labo" / "config" / "decoupage.json"

AGENT = "telechargeur-donnees-historiques/1.0 (python-urllib; usage personnel)"
PAUSE_S = 10.0          # pause minimale entre deux requêtes vers le même site
CODES_ARRET = (401, 403, 407, 429, 503)

# Indice Fusion Markets -> (symbole Exness, symbole HistData). None = absent de la source.
CORRESPONDANCE = {
    "NAS100": ("USTEC", "NSXUSD"),
    "US500": ("US500", "SPXUSD"),
    "US30": ("US30", None),          # HistData n'a pas le Dow Jones (UDXUSD = indice du dollar)
    "GER40": ("DE30", "GRXEUR"),
    "UK100": ("UK100", "UKXGBP"),
    "FRA40": ("FR40", "FRXEUR"),
    "EUSTX50": ("STOXX50", "ETXEUR"),
    "AUS200": ("AUS200", "AUXAUD"),
    "JPN225": ("JP225", "JPXJPY"),
    "HK50": ("HK50", "HKXHKD"),
}
HISTDATA_INDICES = sorted(v[1] for v in CORRESPONDANCE.values() if v[1])


class ArretPoli(RuntimeError):
    """Le site refuse ou limite : on s'arrête sans insister."""


# --------------------------------------------------------------------------------------
# Réseau : une requête à la fois, pause, journal
# --------------------------------------------------------------------------------------
_derniere_requete: dict[str, float] = {}


def _journal(ligne: dict) -> None:
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def requete(url: str, donnees: dict | None = None, entetes: dict | None = None,
            pause: float = PAUSE_S, delai: float = 300.0, essais: int = 3,
            vers: Path | None = None) -> tuple[int, dict, bytes]:
    """GET (ou POST si `donnees`) poli. Renvoie (code HTTP, en-têtes, corps).

    Si `vers` est donné, le corps est écrit dans ce fichier au fil de l'eau (gros fichiers) et le corps
    renvoyé est vide ; la taille est contrôlée contre l'en-tête Content-Length.
    404 est renvoyé tel quel (fichier absent). Les codes de refus lèvent ArretPoli.
    Les pannes de réseau et les erreurs 5xx sont retentées `essais` fois, avec des attentes longues.
    """
    hote = urllib.parse.urlsplit(url).hostname or ""
    corps = urllib.parse.urlencode(donnees).encode() if donnees is not None else None
    h = {"User-Agent": AGENT}
    h.update(entetes or {})
    derniere_erreur = ""
    for k in range(essais):
        attente = _derniere_requete.get(hote, 0.0) + pause - time.time()
        if attente > 0:
            time.sleep(attente)
        t0 = time.time()
        code, tete, contenu, recu = 0, {}, b"", 0
        try:
            req = urllib.request.Request(url, data=corps, headers=h, method="POST" if corps is not None else "GET")
            with urllib.request.urlopen(req, timeout=delai) as r:
                tete = dict(r.headers)
                if vers is None:
                    contenu = r.read()
                    recu = len(contenu)
                else:
                    vers.parent.mkdir(parents=True, exist_ok=True)
                    with open(vers, "wb") as f:
                        for bloc in iter(lambda: r.read(1 << 20), b""):
                            f.write(bloc)
                            recu += len(bloc)
                attendu = int(tete.get("Content-Length") or 0)
                if attendu and attendu != recu:
                    raise IOError(f"taille reçue {recu} != {attendu} annoncée")
                code = r.status
        except urllib.error.HTTPError as e:
            code, tete = e.code, dict(e.headers or {})
            derniere_erreur = f"HTTP {e.code}"
        except Exception as e:  # panne de réseau, délai dépassé, coupure
            derniere_erreur = repr(e)
        finally:
            _derniere_requete[hote] = time.time()
        _journal({"quand": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "methode": "POST" if corps is not None else "GET", "url": url, "code": code,
                  "octets": recu, "duree_s": round(time.time() - t0, 2),
                  "erreur": derniere_erreur if code != 200 else ""})
        if code in CODES_ARRET:
            raise ArretPoli(f"{hote} répond HTTP {code} : refus ou limite du site, on n'insiste pas ({url})")
        if code in (200, 404):
            return code, tete, contenu
        time.sleep(30 + 90 * k)  # panne passagère : on attend longtemps avant de réessayer
    raise IOError(f"échec après {essais} essais : {url} ({derniere_erreur})")


# --------------------------------------------------------------------------------------
# Zone scellée
# --------------------------------------------------------------------------------------
def debut_scelle() -> dt.date:
    d = json.loads(DECOUPAGE.read_text(encoding="utf-8"))
    return dt.date.fromisoformat(d["scelle"]["debut"])


def _fin_periode(an: int, mois: int | None) -> dt.date:
    """Premier jour qui suit la période (mois, ou année entière si mois est None)."""
    if mois is None:
        return dt.date(an + 1, 1, 1)
    return dt.date(an + (mois == 12), mois % 12 + 1, 1)


def refuse_scelle(an: int, mois: int | None) -> bool:
    """Vrai si la période touche la zone scellée (fin de période après le début du scellé)."""
    return _fin_periode(an, mois) > debut_scelle()


# --------------------------------------------------------------------------------------
# HistData.com
# --------------------------------------------------------------------------------------
HD_BASE = "https://www.histdata.com/download-free-forex-historical-data/?/ascii"
HD_GET = "https://www.histdata.com/get.php"
HD_RUBRIQUE = {"ticks": ("tick-data-quotes", "T"), "m1": ("1-minute-bar-quotes", "M1")}


def _sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def chemin_histdata(sym: str, genre: str, an: int, mois: int | None) -> Path:
    code = HD_RUBRIQUE[genre][1]
    periode = f"{an}{mois:02d}" if mois is not None else f"{an}"
    return DOSSIER / "histdata" / sym / f"{sym}_{code}_{periode}.zip"


def _controler_zip(contenu: bytes, sym: str, code: str, periode: str) -> dict:
    """Vérifie l'archive reçue (signature, intégrité, nom du CSV attendu). Renvoie la liste des fichiers."""
    if contenu[:2] != b"PK":
        raise IOError(f"réponse inattendue (pas un zip) : {contenu[:80]!r}")
    with zipfile.ZipFile(io.BytesIO(contenu)) as z:
        abime = z.testzip()
        if abime is not None:
            raise IOError(f"archive abîmée : {abime}")
        noms = {i.filename: i.file_size for i in z.infolist()}
    attendu = f"DAT_ASCII_{sym}_{code}_{periode}.csv"
    if attendu not in noms:
        raise IOError(f"{attendu} absent de l'archive : {sorted(noms)}")
    return noms


def histdata_fichier(sym: str, genre: str, an: int, mois: int | None, pause: float = PAUSE_S) -> dict:
    """Télécharge un fichier HistData (ticks d'un mois, ou M1 d'une année / d'un mois). Reprise : saute s'il existe."""
    sym = sym.upper()
    rubrique, code = HD_RUBRIQUE[genre]
    periode = f"{an}{mois:02d}" if mois is not None else f"{an}"
    etiquette = {"source": "histdata", "sym": sym, "genre": genre, "periode": periode}
    if refuse_scelle(an, mois):
        return etiquette | {"etat": "refuse_scelle"}
    dest = chemin_histdata(sym, genre, an, mois)
    fiche = dest.with_suffix(".json")
    if dest.exists() and fiche.exists():
        return etiquette | {"etat": "deja", "fichier": str(dest)}
    page = f"{HD_BASE}/{rubrique}/{sym.lower()}/{an}" + (f"/{mois}" if mois is not None else "")
    code_http, _, html = requete(page, pause=pause)
    if code_http == 404:
        return etiquette | {"etat": "absent"}
    m = re.search(rb'<form id="file_down".*?</form>', html, flags=re.S)
    if not m:
        # la page existe mais ne propose pas ce fichier (période non publiée)
        return etiquette | {"etat": "absent", "detail": "pas de formulaire de téléchargement sur la page"}
    champs = {k.decode(): v.decode() for k, v in re.findall(rb'name="(\w+)"[^>]*value="([^"]*)"', m.group(0))}
    # on ne renvoie au site que ce qu'il nous a donné, après contrôle
    if not re.fullmatch(r"[0-9a-f]{16,64}", champs.get("tk", "")):
        raise IOError(f"jeton inattendu sur {page}")
    if (champs.get("fxpair"), champs.get("timeframe"), champs.get("platform")) != (sym, code, "ASCII"):
        raise IOError(f"formulaire inattendu sur {page} : {champs.get('fxpair')}, {champs.get('timeframe')}")
    if champs.get("datemonth") != periode:
        return etiquette | {"etat": "absent", "detail": f"le site propose {champs.get('datemonth')} au lieu de {periode}"}
    code_http, tete, contenu = requete(HD_GET, donnees=champs, entetes={"Referer": page}, pause=pause)
    if code_http != 200:
        return etiquette | {"etat": "absent", "detail": f"HTTP {code_http} sur get.php"}
    attendu = int(tete.get("Content-Length") or 0)
    if attendu and attendu != len(contenu):
        raise IOError(f"taille reçue {len(contenu)} != {attendu} annoncée ({sym} {periode})")
    noms = _controler_zip(contenu, sym, code, periode)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".zip.part")
    tmp.write_bytes(contenu)
    tmp.replace(dest)
    meta = etiquette | {
        "page": page, "telecharge_le": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "octets": len(contenu), "sha256": _sha256(dest), "contenu": noms,
        "fuseau": "heure du fichier = UTC-5 fixe (EST sans heure d'été) d'après le site ; À VÉRIFIER par "
                  "corrélation avec Exness avant usage (voir docs/recherche/sources_donnees.md)",
    }
    fiche.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return etiquette | {"etat": "ok", "fichier": str(dest), "octets": len(contenu)}


def _periodes_histdata(genre: str, debut: tuple[int, int], fin: tuple[int, int]) -> list[tuple[int, int | None]]:
    """Fichiers à demander pour couvrir [debut, fin] (bornes AAAA-MM incluses).

    Ticks : un fichier par mois. M1 : un fichier par année passée, un par mois pour l'année en cours.
    """
    an_courant = dt.datetime.now(dt.timezone.utc).year
    res: list[tuple[int, int | None]] = []
    y, m = debut
    while (y, m) <= fin:
        if genre == "m1" and y < an_courant:
            if (y, None) not in res:
                res.append((y, None))
        else:
            res.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return res


# --------------------------------------------------------------------------------------
# Alpari — archive publique de ticks (répertoires ouverts sur https://ticks.alpari.org/)
# --------------------------------------------------------------------------------------
ALPARI_BASE = "https://ticks.alpari.org"


def chemin_alpari(sym: str, an: int, mois: int, serveur: str = "mt5") -> Path:
    return DOSSIER / "alpari" / sym / f"{an}{mois:02d}_{serveur}_{sym}.zip"


def alpari_fichier(sym: str, an: int, mois: int, serveur: str = "mt5", pause: float = PAUSE_S) -> dict:
    """Télécharge un mois de ticks Alpari (un zip par mois). Reprise : saute s'il existe.

    Le nom du symbole est sensible à la casse (ex. NETH25, SPN35, CHINAH, US30, Jap225_m).
    """
    periode = f"{an}{mois:02d}"
    etiquette = {"source": "alpari", "sym": sym, "genre": f"ticks-{serveur}", "periode": periode}
    if not re.fullmatch(r"[A-Za-z0-9_.\-]+", sym) or not re.fullmatch(r"[a-z0-9]+", serveur):
        raise ValueError(f"symbole ou serveur inattendu : {sym!r}, {serveur!r}")
    if refuse_scelle(an, mois):
        return etiquette | {"etat": "refuse_scelle"}
    dest = chemin_alpari(sym, an, mois, serveur)
    fiche = dest.with_suffix(".json")
    if dest.exists() and fiche.exists():
        return etiquette | {"etat": "deja", "fichier": str(dest)}
    url = f"{ALPARI_BASE}/{serveur}/{sym}/{an}/{periode}_{serveur}_{sym}.zip"
    tmp = dest.with_suffix(".zip.part")
    code_http, _, _ = requete(url, pause=pause, vers=tmp)
    if code_http != 200:
        tmp.unlink(missing_ok=True)
        return etiquette | {"etat": "absent"}
    with open(tmp, "rb") as f:
        if f.read(2) != b"PK":
            tmp.unlink(missing_ok=True)
            raise IOError(f"réponse inattendue (pas un zip) : {url}")
    with zipfile.ZipFile(tmp) as z:
        abime = z.testzip()
        if abime is not None:
            tmp.unlink(missing_ok=True)
            raise IOError(f"archive abîmée : {abime}")
        noms = {i.filename: i.file_size for i in z.infolist()}
    tmp.replace(dest)
    meta = etiquette | {
        "page": url, "telecharge_le": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "octets": dest.stat().st_size, "sha256": _sha256(dest), "contenu": noms,
    }
    fiche.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return etiquette | {"etat": "ok", "fichier": str(dest), "octets": meta["octets"]}


# --------------------------------------------------------------------------------------
# Lecture des fichiers HistData (pour les contrôles de concordance)
# --------------------------------------------------------------------------------------
def lire_histdata(chemin: str | Path, decalage_h: float = 5.0):
    """Lit une archive HistData. `decalage_h` = heures à AJOUTER à l'heure du fichier pour obtenir l'UTC.

    Ticks -> dict(t_ms, bid, ask) ; M1 -> dict(t_s [début de minute], o, h, l, c) sur le bid.
    Le site annonce « EST sans heure d'été » (donc +5 h). Ne pas le croire sur parole : mesurer le
    décalage réel avec `decalage_mesure` avant toute comparaison.
    """
    import numpy as np
    import polars as pl
    chemin = Path(chemin)
    with zipfile.ZipFile(chemin) as z:
        csv = [i for i in z.infolist() if i.filename.lower().endswith(".csv")]
        if len(csv) != 1:
            raise ValueError(f"{chemin}: {len(csv)} fichiers CSV")
        brut = z.read(csv[0])
    ticks = "_T_" in csv[0].filename
    dec_ms = int(round(decalage_h * 3600 * 1000))
    if ticks:
        df = pl.read_csv(io.BytesIO(brut), has_header=False, new_columns=["dt", "bid", "ask", "vol"],
                         schema_overrides={"dt": pl.String, "bid": pl.Float64, "ask": pl.Float64})
        t = df["dt"].str.strptime(pl.Datetime("ms"), "%Y%m%d %H%M%S%3f").dt.epoch("ms").to_numpy() + dec_ms
        return {"t_ms": t, "bid": df["bid"].to_numpy(), "ask": df["ask"].to_numpy()}
    df = pl.read_csv(io.BytesIO(brut), has_header=False, separator=";", new_columns=["dt", "o", "h", "l", "c", "vol"],
                     schema_overrides={"dt": pl.String, "o": pl.Float64, "h": pl.Float64, "l": pl.Float64, "c": pl.Float64})
    t = df["dt"].str.strptime(pl.Datetime("ms"), "%Y%m%d %H%M%S").dt.epoch("ms").to_numpy() + dec_ms
    return {"t_s": (t // 1000).astype(np.int64), "o": df["o"].to_numpy(), "h": df["h"].to_numpy(),
            "l": df["l"].to_numpy(), "c": df["c"].to_numpy()}


def lire_alpari(chemin: str | Path, decalage_h: float = 0.0):
    """Lit un mois de ticks Alpari (un fichier texte par jour dans le zip). Renvoie dict(t_ms, bid, ask).

    Ligne : « 2024-06-03 01:01:00.145.146903<TAB>911.90000000<TAB>912.90000000 » (date heure.millisecondes.numéro).
    `decalage_h` = heures à AJOUTER à l'heure du fichier pour obtenir l'UTC (heure serveur UTC+3 -> -3).
    """
    import numpy as np
    import polars as pl
    morceaux = []
    with zipfile.ZipFile(chemin) as z:
        for info in sorted(z.infolist(), key=lambda i: i.filename):
            if not info.filename.lower().endswith(".txt") or info.file_size < 40:
                continue
            df = pl.read_csv(io.BytesIO(z.read(info)), separator="\t", has_header=True,
                             schema_overrides={"RateDateTime": pl.String, "RateBid": pl.Float64, "RateAsk": pl.Float64})
            morceaux.append(df)
    if not morceaux:
        return {"t_ms": np.zeros(0, np.int64), "bid": np.zeros(0), "ask": np.zeros(0)}
    df = pl.concat(morceaux)
    t = df["RateDateTime"].str.slice(0, 23).str.strptime(pl.Datetime("ms"), "%Y-%m-%d %H:%M:%S%.3f").dt.epoch("ms").to_numpy()
    return {"t_ms": t + int(round(decalage_h * 3600 * 1000)), "bid": df["RateBid"].to_numpy(), "ask": df["RateAsk"].to_numpy()}


def decalage_mesure(min_a, prix_a, min_b, prix_b, heures=range(-12, 13)) -> list[tuple[int, int, float]]:
    """Cherche le décalage horaire entre deux séries 1 minute par corrélation des variations.

    min_a/min_b : numéros de minute Unix (croissants, uniques) ; prix_a/prix_b : clôtures.
    Renvoie [(heures ajoutées à b, nombre de paires, corrélation)] ; le bon décalage a une corrélation proche de 1.
    """
    import numpy as np
    res = []
    for h in heures:
        commun, ia, ib = np.intersect1d(min_a, min_b + 60 * h, return_indices=True)
        suite = np.diff(commun) == 1
        if suite.sum() < 100:
            res.append((h, int(suite.sum()), float("nan")))
            continue
        ra, rb = np.diff(prix_a[ia])[suite], np.diff(prix_b[ib])[suite]
        res.append((h, int(suite.sum()), float(np.corrcoef(ra, rb)[0, 1])))
    return res


# --------------------------------------------------------------------------------------
# Commandes
# --------------------------------------------------------------------------------------
def _am(texte: str) -> tuple[int, int]:
    a, m = texte.split("-")
    return int(a), int(m)


def cmd_histdata(a) -> int:
    debut, fin = _am(a.debut), _am(a.fin)
    symboles = [s.upper() for s in (a.symboles or HISTDATA_INDICES)]
    taches = [(s, y, m) for s in symboles for (y, m) in _periodes_histdata(a.type, debut, fin)]
    print(f"{len(taches)} fichiers à examiner, pause {a.pause:.0f} s entre deux requêtes", flush=True)
    for i, (s, y, m) in enumerate(taches, 1):
        try:
            r = histdata_fichier(s, a.type, y, m, pause=a.pause)
        except ArretPoli as e:
            print(f"ARRÊT : {e}", flush=True)
            return 2
        except Exception as e:
            r = {"source": "histdata", "sym": s, "genre": a.type, "periode": f"{y}{'' if m is None else f'{m:02d}'}",
                 "etat": "erreur", "detail": repr(e)}
        print(f"[{i}/{len(taches)}] {r}", flush=True)
    return 0


def cmd_alpari(a) -> int:
    debut, fin = _am(a.debut), _am(a.fin)
    taches = []
    for s in a.symboles:
        y, m = debut
        while (y, m) <= fin:
            taches.append((s, y, m))
            m += 1
            if m == 13:
                y, m = y + 1, 1
    print(f"{len(taches)} fichiers à examiner, pause {a.pause:.0f} s entre deux requêtes", flush=True)
    for i, (s, y, m) in enumerate(taches, 1):
        try:
            r = alpari_fichier(s, y, m, serveur=a.serveur, pause=a.pause)
        except ArretPoli as e:
            print(f"ARRÊT : {e}", flush=True)
            return 2
        except Exception as e:
            r = {"source": "alpari", "sym": s, "periode": f"{y}{m:02d}", "etat": "erreur", "detail": repr(e)}
        print(f"[{i}/{len(taches)}] {r}", flush=True)
    return 0


def cmd_etat(_a) -> int:
    if not DOSSIER.exists():
        print("aucune donnée secondaire")
        return 0
    total = 0
    for fiche in sorted(DOSSIER.glob("*/*/*.json")):
        m = json.loads(fiche.read_text(encoding="utf-8"))
        total += m.get("octets", 0)
        print(f"{m.get('source')}\t{m.get('sym')}\t{m.get('genre')}\t{m.get('periode')}\t{m.get('octets')} octets\t{m.get('telecharge_le')}")
    print(f"total : {total / 1e6:.1f} Mo")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = p.add_subparsers(dest="commande", required=True)
    h = sp.add_parser("histdata", help="ticks ou barres 1 minute de HistData.com")
    h.add_argument("symboles", nargs="*", help=f"par défaut : {' '.join(HISTDATA_INDICES)}")
    h.add_argument("--type", choices=("m1", "ticks"), default="m1")
    h.add_argument("--debut", required=True, help="AAAA-MM")
    h.add_argument("--fin", required=True, help="AAAA-MM")
    h.add_argument("--pause", type=float, default=PAUSE_S, help="secondes entre deux requêtes (minimum 5)")
    h.set_defaults(f=cmd_histdata)
    al = sp.add_parser("alpari", help="ticks de l'archive publique Alpari (un zip par mois)")
    al.add_argument("symboles", nargs="+", help="ex. NETH25 SPN35 CHINAH US30 (casse exacte)")
    al.add_argument("--serveur", default="mt5")
    al.add_argument("--debut", required=True, help="AAAA-MM")
    al.add_argument("--fin", required=True, help="AAAA-MM")
    al.add_argument("--pause", type=float, default=PAUSE_S, help="secondes entre deux requêtes (minimum 5)")
    al.set_defaults(f=cmd_alpari)
    e = sp.add_parser("etat", help="liste les fichiers secondaires présents")
    e.set_defaults(f=cmd_etat)
    a = p.parse_args()
    if getattr(a, "pause", PAUSE_S) < 5:
        p.error("pause minimale : 5 secondes")
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
