"""Recette d'un champion : tout ce qu'il faut pour refaire ses décisions SANS réapprendre.

Pour chaque pli de la marche en avant : ses dates, le réglage choisi, et la règle ou les modèles retenus (LightGBM, format
texte). Le tout est écrit par la commande « banc » dans rapports/etape2/bancs/<variante>/recettes/<SYM>_<protocole>/ :
    recette.json            plis, réglages, et l'empreinte SHA-256 de chaque fichier de modèle
    <pli>_<rang>.txt        un modèle appris par le pli

Le banc (labo/banc/etape2.py) et le générateur donné au juge de causalité (labo/banc/generateur.py) jouent une recette avec les
MÊMES fonctions, celles de ce fichier. Le banc relit la recette qu'il vient d'écrire et refuse de finir si elle ne redonne pas
exactement ses décisions (`refaire`).

La fiche d'un pli (« jeu ») dit comment jouer. Elle rend, pour chaque ligne, une note, un sens et un trade (`noter`) ; la ligne
est candidate si sa note atteint le seuil :
    signaux     la règle `regle`, avec le filtre d'heures `filtre` : note 1 quand elle donne un signal
    ia          sens = celui que préfère le modèle ; note = avantage net attendu, en unités (labo/banc/modele.py)
    ia_filtre   sens = celui de la règle `regle` ; note = gain net attendu du trade de la règle selon le modèle, en unités
    ia_trades   un modèle par trade proposé ; le trade et le sens joués sont ceux qui ont la meilleure note : avantage net
                attendu divisé par le stop (donc par le risque pris), et par la racine de la durée si `critere` le demande
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
from pathlib import Path

import numpy as np

from labo.banc import calculs, modele, signaux

FORMAT = 1
CRITERES = ("risque", "risque_et_duree")
FACTEURS = {"objectif": 1.0, "stop": 1.0, "duree": 1.0, "exigence": 1.0, "risque": 1.0}   # voisins du champion (labo/banc/pieces.py)


def noter(jeu: dict, X: np.ndarray, noms: list[str], modeles: list, permis: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(note, sens, rang du trade) de chaque ligne ; note −inf quand il n'y a rien à prendre.

    `permis` : une colonne par trade du jeu, vrai quand un trade de cette durée est admis à cette ligne."""
    n, genre = X.shape[0], jeu["genre"]
    rang = np.zeros(n, np.int64)
    if genre in ("signaux", "ia_filtre"):
        sens = signaux.regles(X, noms, seulement=jeu["regle"])[jeu["regle"]][1]
        ok = permis[:, 0] & (sens != 0) & signaux.filtre(X, noms, jeu["filtre"])
        note = np.where(ok, 1.0, -np.inf)
        if genre == "ia_filtre" and ok.any():
            note[ok] = modele.gain_attendu(modeles[0], X[ok], sens[ok])
        return note, sens, rang
    if genre not in ("ia", "ia_trades"):
        raise ValueError(f"genre de jeu inconnu : {genre}")
    note, sens = np.full(n, -np.inf), np.ones(n, np.int8)
    for i, ((_, sl, duree), m, fiche) in enumerate(zip(jeu["trades"], modeles, jeu["modeles"])):
        s, a = modele.avantage(X, noms, m, fiche["cout"])
        if genre == "ia_trades":
            a = a / (sl * (np.sqrt(duree / 600.0) if jeu["critere"] == "risque_et_duree" else 1.0))
        mieux = permis[:, i] & (a > note)
        note, sens, rang = np.where(mieux, a, note), np.where(mieux, s, sens).astype(np.int8), np.where(mieux, i, rang)
    return note, sens, rang


def jouer(d: dict, cib: dict, trades: list, idx: np.ndarray, notes: tuple, seuil: float, risque: float, levier: float) -> dict:
    """Trades pris (une position à la fois) parmi les lignes `idx` dont la note atteint `seuil`, avec leur issue dans l'échelle."""
    note, sens, rang = notes
    pa, pv, da, dv = (_selon(cib, trades, c, idx, rang) for c in ("pa", "pv", "da", "dv"))
    duree = np.where(sens > 0, da, dv)
    pris = calculs.une_a_la_fois(d["t_dec"][idx], duree, (note >= seuil) & np.isfinite(note))
    k, s, q = idx[pris], sens[pris].astype(np.int8), rang[pris]
    pnl = np.where(s > 0, pa[pris], pv[pris])
    tp, sl, dmax = (np.asarray([t[c] for t in trades])[q] for c in range(3))
    r = calculs.rendement({"prix": d["prix"][k], "unite": d["unite"][k]}, pnl, sl, risque, levier)
    return {"k": k, "sens": s, "pnl": pnl, "r": r, "jour": d["jour"][k].astype(np.int64), "duree": duree[pris].astype(np.int64),
            "tp": tp.astype(np.float64), "sl": sl.astype(np.float64), "duree_max": dmax.astype(np.int64)}


def _selon(cib: dict, trades: list, champ: str, idx: np.ndarray, rang: np.ndarray) -> np.ndarray:
    """Valeur de `champ` pour le trade retenu à chaque ligne."""
    if len(trades) == 1:
        return cib[tuple(trades[0])][champ][idx]
    return np.choose(rang, [cib[tuple(t)][champ][idx] for t in trades])


def permis_de(cib: dict, trades: list, idx: np.ndarray) -> np.ndarray:
    return np.stack([cib[tuple(t)]["ok"][idx] for t in trades], axis=1)


# ------------------------------------------------------------------ écriture et relecture
def _iso(jour: int) -> str:
    return (_dt.date(1970, 1, 1) + _dt.timedelta(days=int(jour))).isoformat()


def ecrire(dossier: Path, entete: dict, plis: list[dict]) -> Path:
    """Écrit la recette. `plis` : {nom, test: (début, fin) en journées de séance, jeu: fiche ou None}, chaque fiche portant le
    texte de ses modèles dans `modeles[i]["texte"]`. Rend le chemin de recette.json."""
    dossier.mkdir(parents=True, exist_ok=True)
    for f in dossier.glob("*.txt"):                                     # les modèles d'une ancienne version de la recette
        f.unlink()
    fichiers, lignes = {}, []
    for p in plis:
        jeu = p["jeu"]
        if jeu is not None:
            fiches = []
            for i, x in enumerate(jeu.get("modeles", [])):
                nom = f"{p['nom']}_{i}.txt"
                octets = x["texte"].encode("utf-8")
                (dossier / nom).write_bytes(octets)
                fichiers[nom] = hashlib.sha256(octets).hexdigest()
                fiches.append({"fichier": nom} | {k: y for k, y in x.items() if k != "texte"})
            jeu = jeu | {"modeles": fiches}
        lignes.append({"nom": p["nom"], "jours": [int(x) for x in p["test"]], "test": [_iso(x) for x in p["test"]], "jeu": jeu})
    chemin = dossier / "recette.json"
    chemin.write_text(json.dumps({"format": FORMAT, **entete, "plis": lignes, "fichiers": fichiers}, indent=1, ensure_ascii=False), encoding="utf-8")
    return chemin


def lire(chemin: Path) -> dict:
    with open(chemin, encoding="utf-8") as f:
        rec = json.loads(f.read())
    if rec.get("format") != FORMAT:
        raise ValueError(f"recette d'un autre format : {chemin}")
    return rec


def modeles_du_pli(dossier: Path, rec: dict, jeu: dict) -> list:
    """Modèles d'un pli, relus par `open` et contrôlés par leur empreinte."""
    res = []
    for x in jeu.get("modeles", []):
        with open(Path(dossier) / x["fichier"], "rb") as f:
            octets = f.read()
        if hashlib.sha256(octets).hexdigest() != rec["fichiers"][x["fichier"]]:
            raise ValueError(f"modèle changé depuis l'écriture de la recette : {x['fichier']}")
        res.append(modele.relire(octets.decode("utf-8")))
    return res


def refaire(chemin: Path, d: dict, cib: dict) -> list[dict]:
    """Rejoue la recette relue du disque sur le jeu de données : un paquet de trades par pli (`jouer`)."""
    rec, res = lire(chemin), []
    for p in rec["plis"]:
        if p["jeu"] is None:
            continue
        idx = np.where((d["jour"] >= p["jours"][0]) & (d["jour"] < p["jours"][1]))[0]
        jeu = p["jeu"]
        notes = noter(jeu, d["X"][idx], d["noms"], modeles_du_pli(chemin.parent, rec, jeu), permis_de(cib, jeu["trades"], idx))
        res.append(jouer(d, cib, jeu["trades"], idx, notes, jeu["seuil"], rec["risque"], calculs.levier_de(rec["symbole"])))
    return res
