"""Générateur d'un champion du banc : refait ses décisions à partir du marché qu'on lui donne, et de rien d'autre.

C'est la fonction que relance le juge de causalité (contrat : en-tête de outils/causalite.py). Elle ne lit que
    - le marché donné (couche d'une seconde) : bougies M1 et indicateurs y sont recalculés par le même code que le jeu de données
      (labo/barres.py, labo/banc/indicateurs.py) ; le jeu de données lui-même, sous donnees/, n'est jamais ouvert ;
    - la recette du champion (labo/banc/recettes.py) : réglages et modèles de chaque pli, déclarés dans `f.fichiers`.
Le pli, donc le modèle, est celui dont les journées de test contiennent la journée de séance de la décision.

    from labo.banc import generateur
    decisions = generateur.pour("rapports/etape2/bancs/<variante>/recettes/USTEC_long/recette.json")
    colonnes = decisions(marche)            # t_dec, sens, tp, sl, duree_max, fraction

    python3 -m labo.banc.generateur ecrire USTEC --variante NOM --protocole long     -> labo/banc/champions/etape2_USTEC.py
                                                  (à donner au juge : --generateur labo.banc.champions.etape2_USTEC:decisions)

Ordre des règles, le même que celui du banc : bougies valides et courtier ouvert → admission (`marche.limites`) et spread permis →
note du modèle ou de la règle, seuil du pli → une position à la fois d'après l'échelle → moteur → une position à la fois d'après
le moteur, tailles que le compte permet, ordres sans place retirés (`calculs.retenir`).

Ce que « une position à la fois » lit : la fin des positions déjà prises. Une position encore ouverte à la dernière seconde connue
bloque les suivantes, que l'on sache ou non quand elle finira : couper le marché après une décision ne la change donc pas.
Le banc n'a aucune règle de plus (labo/banc/calculs.py, `eligibles`) : quand la source s'arrête avant la fin de la période, les
dernières décisions sont gardées des deux côtés et valorisées à la dernière cotation connue.
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import lightgbm  # noqa: F401 — importés ici : le juge ferme les fichiers pendant ses appels, tout doit être chargé avant
import numba.np.ufunc.parallel  # noqa: F401
import numpy as np
from numba.core.errors import NumbaSystemWarning

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import barres, etiquettes, marche, moteur  # noqa: E402
from labo.banc import calculs, indicateurs, recettes  # noqa: E402
from labo.donnees import acces  # noqa: E402
from outils.temps import jour_de_seance  # noqa: E402

# un avertissement sans effet, répété à chaque appel du juge : fichiers fermés, numba ne peut pas créer un verrou inutile ici
warnings.filterwarnings("ignore", message=".*Could not obtain multiprocessing lock", category=NumbaSystemWarning)

MIN_BOUGIES_AVANT = 400                 # comme labo/banc/jeu.py (qui ne s'importe pas ici : il lit le registre des zones) ; vérifié par les essais
ELAN_JOURS = 26                         # journées ouvrables avant la première décision : au moins les 35 jours civils du jeu de données
COLONNES = {"t_dec": np.int64, "sens": np.int64, "tp": np.float64, "sl": np.float64, "duree_max": np.int64, "fraction": np.float64}


def _vide() -> dict:
    return {c: np.zeros(0, t) for c, t in COLONNES.items()}


def lignes_du_marche(m: dict, sym: str) -> dict:
    """Les lignes que le jeu de données aurait sur ce marché : une par bougie M1 où une décision est possible."""
    b = barres.bougies_m1(m)
    ind = indicateurs.calculer(sym, b, np.asarray(m["demi"], dtype=np.float64)[b["premier"]])
    i = np.where(ind["ouvert"] & ind["valide"] & (np.arange(b["t"].shape[0]) >= MIN_BOUGIES_AVANT))[0]
    return {"t_dec": b["t"][i].astype(np.int64), "jour": ind["jour"][i], "X": ind["X"][i], "unite": ind["unite"][i].astype(np.float64),
            "prix": b["o"][i].astype(np.float64), "demi": np.asarray(m["demi"], dtype=np.float64)[b["premier"][i]], "noms": ind["noms"]}


def _durees(m: dict, d: dict, k: np.ndarray, sens: np.ndarray, rang: np.ndarray, trades: list) -> np.ndarray:
    """Durée (secondes) de chaque trade candidat d'après l'échelle, comme dans le jeu de données."""
    c, res = marche.config(), np.zeros(k.shape[0], np.int64)
    for q, (tp, sl, duree) in enumerate(trades):
        i = np.where(rang == q)[0]
        if i.shape[0] == 0:
            continue
        ech = etiquettes.echelle(m, d["t_dec"][k[i]], d["unite"][k[i]], np.array([tp]), np.array([sl]), np.array([int(duree)]),
                                 trou_s=int(c["trou_s"]), marge_s=int(c["marge_admission_s"]) + 60)
        for s in (1, -1):
            cote = sens[i] == s
            res[i[cote]] = etiquettes.issue(ech, 0, 0, 0, s)[2][cote]
    return res


def _modifier(jeu: dict, f: dict) -> tuple[list, float]:
    """(trades, seuil) du jeu après les facteurs d'un voisin ; tous à 1 pour le champion."""
    trades = [(tp * f["objectif"], sl * f["stop"], int(round(duree * f["duree"]))) for tp, sl, duree in jeu["trades"]]
    return trades, jeu["seuil"] * f["exigence"]


def _candidats(m: dict, rec: dict, d: dict, modeles: dict, lim: dict, facteurs: dict) -> dict:
    """Décisions de tous les plis après « une position à la fois » de l'échelle (avant le moteur)."""
    permis, morceaux = calculs.spread_permis(d["prix"], d["demi"]) & (d["unite"] > 0), []
    levier = calculs.levier_de(rec["symbole"])
    for p in rec["plis"]:
        jeu = p["jeu"]
        i = np.where((d["jour"] >= p["jours"][0]) & (d["jour"] < p["jours"][1]))[0]
        if jeu is None or i.shape[0] == 0:
            continue
        trades, seuil = _modifier(jeu, facteurs)
        ok = np.stack([(lim["admis"](t[2]) & permis)[i] for t in trades], axis=1)
        note, sens, rang = recettes.noter(jeu, d["X"][i], d["noms"], modeles(p), ok)
        c = np.where((note >= seuil) & np.isfinite(note))[0]
        k, sens, rang = i[c], sens[c].astype(np.int64), rang[c]
        duree = _durees(m, d, k, sens, rang, trades)
        pris = calculs.une_a_la_fois(d["t_dec"][k], duree, np.ones(k.shape[0], bool))
        k, sens, rang = k[pris], sens[pris], rang[pris]
        tp, sl, dmax = (np.asarray([t[x] for t in trades])[rang] for x in range(3))
        morceaux.append({"t_dec": d["t_dec"][k], "sens": sens, "tp": tp * d["unite"][k], "sl": sl * d["unite"][k], "duree_max": dmax.astype(np.int64),
                         "fraction": calculs.fraction(d["prix"][k], d["unite"][k], sl, rec["risque"] * facteurs["risque"], levier)})
    if not morceaux:
        return _vide()
    o = {c: np.concatenate([x[c] for x in morceaux]) for c in COLONNES}
    debut, fin = (acces._s(x) for x in rec["periode"])
    garde = (o["t_dec"] >= debut) & (o["t_dec"] < fin)
    return {c: x[garde] for c, x in o.items()}


def decider(m: dict, rec: dict, modeles, facteurs: dict | None = None, d: dict | None = None, avec_liste: bool = False):
    """Décisions du champion sur ce marché. `modeles(pli)` rend les modèles du pli ; `facteurs` : voisin du champion ; `d` : lignes déjà
    calculées sur ce même marché (`lignes_du_marche`) ; `avec_liste` : rendre aussi la liste d'ordres du moteur, ligne pour ligne."""
    sym = rec["symbole"]
    if np.shape(m["sec"])[0] == 0:
        return (_vide(), None) if avec_liste else _vide()
    d = d or lignes_du_marche(m, sym)
    o = _candidats(m, rec, d, modeles, marche.limites(m, d["t_dec"], sym), recettes.FACTEURS | (facteurs or {}))
    if o["t_dec"].shape[0] == 0:
        return (_vide(), None) if avec_liste else _vide()
    o["t_limite"] = marche.limites(m, o["t_dec"], sym)["t_limite"]
    r = moteur.simuler(m, o, **marche.parametres_moteur())
    table = moteur.vers_table(r, o, o["fraction"], groupe=np.arange(o["t_dec"].shape[0]), sec=m["sec"])
    table, _ = calculs.retenir(table, calculs.levier_de(sym))
    k = table["groupe"].to_numpy(np.int64)
    prises = {c: o[c][k] for c in COLONNES} | {"fraction": table["fraction"].to_numpy(np.float64)}
    return (prises, table) if avec_liste else prises


def _nom_declare(chemin: Path) -> str:
    """Chemin écrit dans `f.fichiers` : relatif au projet s'il y est, entier sinon (bac à sable des essais)."""
    chemin = chemin.resolve()
    return str(chemin.relative_to(RACINE)) if chemin.is_relative_to(RACINE) else str(chemin)


def pour(recette: str | Path, sha256: str | None = None):
    """Fonction `f(marche) -> colonnes` du champion décrit par ce fichier recette.json (chemin relatif au projet, ou entier).
    `sha256` : empreinte attendue du fichier (celle que porte le module du champion) ; une recette retouchée est refusée."""
    chemin = (RACINE / recette).resolve()
    rec = recettes.lire(chemin, sha256)
    deja: dict = {}

    def modeles(p: dict) -> list:
        if p["nom"] not in deja:
            deja[p["nom"]] = recettes.modeles_du_pli(chemin.parent, rec, p["jeu"])
        return deja[p["nom"]]

    def decisions(m: dict) -> dict:
        return decider(m, rec, modeles)

    decisions.fichiers = [_nom_declare(chemin)] + [_nom_declare(chemin.parent / f) for f in rec["fichiers"]]
    decisions.elan_jours = ELAN_JOURS
    decisions.portefeuille = {"max_positions": 1}
    decisions.recette, decisions.modeles = rec, modeles
    return decisions


def ecrire_module(recette: Path, dossier: Path | None = None, nom: str | None = None) -> Path:
    """Écrit le petit module du champion (celui que nomme la commande du juge) et rend son chemin."""
    rec = recettes.lire(recette)
    dossier = dossier or RACINE / "labo" / "banc" / "champions"
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"{nom or 'etape2_' + rec['symbole']}.py"
    chemin.write_text(f'''"""Générateur du champion {rec["variante"]}, {rec["symbole"]}, protocole {rec["protocole"]} (écrit par labo/banc/generateur.py)."""
from labo.banc import generateur

decisions = generateur.pour({_nom_declare(Path(recette))!r},
                            sha256="{recettes.empreinte(recette)}")
''', encoding="utf-8")
    return chemin


def ecarts(a: dict, b: dict) -> list[str]:
    """Différences entre deux suites de décisions, au bit près (vide si elles sont les mêmes)."""
    if a["t_dec"].shape != b["t_dec"].shape:
        x, y = set(a["t_dec"].tolist()), set(b["t_dec"].tolist())
        return [f"{a['t_dec'].shape[0]} décisions contre {b['t_dec'].shape[0]} ; seulement dans la première : {sorted(x - y)[:3]}, dans la seconde : {sorted(y - x)[:3]}"]
    return [f"{c} : {int((a[c] != b[c]).sum())} différences (la plus grande : {float(np.max(np.abs(a[c].astype(np.float64) - b[c]))):.3g})"
            for c in COLONNES if not np.array_equal(a[c].astype(COLONNES[c]), b[c].astype(COLONNES[c]))]


def dans_les_journees(o: dict, premier: int, dernier: int) -> dict:
    j = jour_de_seance(o["t_dec"])
    g = (j >= premier) & (j <= dernier)
    return {c: o[c][g] for c in COLONNES}


def main() -> int:
    from labo.banc import etape2
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("commande", choices=("ecrire",))
    p.add_argument("symbole")
    p.add_argument("--variante", required=True)
    p.add_argument("--protocole", required=True, choices=("long", "court", "essai"))
    a = p.parse_args()
    chemin = ecrire_module(etape2.chemins(a.variante, a.symbole, a.protocole)["recette"])
    print(json.dumps({"module": f"labo.banc.champions.{chemin.stem}:decisions", "fichier": str(chemin.relative_to(RACINE))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
