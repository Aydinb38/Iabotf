"""Jeu de données commun (v1) : pour chaque indice, à chaque ouverture de bougie M1 pendant les heures où le
courtier visé est ouvert, les indicateurs connus à cet instant (labo/banc/indicateurs.py) et l'échelle des issues
d'un achat et d'une vente (labo/etiquettes.py) pour toutes les combinaisons objectif × stop × durée.

Un fichier par indice et par mois : donnees/jeux/v1/<SYMBOLE>/<AAAA>_<MM>.npz (dossier non versionné, recalculable).

    python3 -m labo.banc.jeu construire USTEC US500 --debut 2019-08 --fin 2025-11 [--scenario base] [--processus 2]

Les distances sont comptées en « unités » : une unité = un écart-type d'une minute (s45 × prix, en points).
Chaque mois est calculé avec 35 jours d'élan avant (indicateurs) et 2 jours après (issues des derniers trades).
La zone scellée est refusée par le gardien (labo/donnees/acces.py).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import barres, etiquettes, marche  # noqa: E402
from labo.banc import indicateurs  # noqa: E402
from outils import scelle  # noqa: E402

VERSION = "v1"
DOSSIER = RACINE / "donnees" / "jeux" / VERSION
MULT = np.array([0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0])        # objectifs et stops, en unités
HORIZONS = np.array([60, 120, 180, 300, 600, 900, 1800, 3600, 7200])           # durées maximales, en secondes
ELAN_JOURS = 35
SUITE_JOURS = 2
MIN_BOUGIES_AVANT = 400


def _iso(d: _dt.date) -> str:
    return d.isoformat()


def _mois_suivant(y: int, m: int) -> tuple[int, int]:
    return (y + 1, 1) if m == 12 else (y, m + 1)


def chemin(sym: str, y: int, m: int, scenario: str = "base") -> Path:
    suffixe = "" if scenario == "base" else f"_{scenario}"
    return DOSSIER / sym / f"{y}_{m:02d}{suffixe}.npz"


def construire_mois(sym: str, y: int, m: int, scenario: str = "base", ecraser: bool = False) -> dict:
    sortie = chemin(sym, y, m, scenario)
    if sortie.exists() and not ecraser:
        return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "deja"}
    t0 = time.time()
    d0 = _dt.date(y, m, 1)
    d1 = _dt.date(*_mois_suivant(y, m), 1)
    debut = d0 - _dt.timedelta(days=ELAN_JOURS)
    fin = d1 + _dt.timedelta(days=SUITE_JOURS)
    # la suite ne doit jamais entrer dans la zone scellée : on la borne au début du scellé
    ds = _dt.date(1970, 1, 1) + _dt.timedelta(days=scelle.debut_scelle() // 86400)
    if d0 >= ds:
        raise PermissionError(f"{sym} {y}-{m:02d} : zone scellée")
    if fin > ds:
        fin = ds
    mar = marche.charger(sym, _iso(debut), _iso(fin), scenario=scenario, motif=f"jeu {VERSION} {sym} {y}-{m:02d}")
    if mar["sec"].shape[0] == 0:
        return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "vide"}
    b = barres.bougies_m1(mar)
    demi_ouv = mar["demi"][b["premier"]]
    ind = indicateurs.calculer(sym, b, demi_ouv)
    t = b["t"]
    s0 = int((d0 - _dt.date(1970, 1, 1)).days) * 86400
    s1 = int((d1 - _dt.date(1970, 1, 1)).days) * 86400
    rang = np.arange(t.shape[0])
    garde = (t >= s0) & (t < s1) & ind["ouvert"] & ind["valide"] & (rang >= MIN_BOUGIES_AVANT)
    idx = np.where(garde)[0]
    if idx.shape[0] == 0:
        return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "vide"}
    t_dec = t[idx]
    unite = ind["unite"][idx]
    ech = etiquettes.echelle(mar, t_dec, unite, MULT, MULT, HORIZONS, **marche.parametres_moteur())
    sortie.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        sortie,
        t_dec=t_dec.astype(np.int64), jour=ind["jour"][idx].astype(np.int32), X=ind["X"][idx],
        unite=unite.astype(np.float32), prix=b["o"][idx].astype(np.float32), demi=ech["demi"],
        sec_avant_ferm=(ind["fin_fenetre"][idx] - t_dec).astype(np.int32), fin_fenetre=ind["fin_fenetre"][idx].astype(np.int64),
        valide=ech["valide"], ecart_achat=ech["ecart_achat"], ecart_vente=ech["ecart_vente"],
        tp_achat=ech["tp_achat"], sl_achat=ech["sl_achat"], tp_vente=ech["tp_vente"], sl_vente=ech["sl_vente"],
        ret_achat=ech["ret_achat"], ret_vente=ech["ret_vente"], t_ech=ech["t_ech"],
        dep_achat=ech["dep_achat"], dep_vente=ech["dep_vente"],
        ns=b["ns"][idx - 1].astype(np.int16), nt=np.minimum(b["nt"][idx - 1], 65535).astype(np.uint16),
    )
    return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "ok", "decisions": int(idx.shape[0]),
            "valides": int(ech["valide"].sum()), "duree_s": round(time.time() - t0, 1)}


def mois_entre(debut: str, fin: str) -> list[tuple[int, int]]:
    y, m = (int(x) for x in debut.split("-")[:2])
    yf, mf = (int(x) for x in fin.split("-")[:2])
    res = []
    while (y, m) <= (yf, mf):
        res.append((y, m))
        y, m = _mois_suivant(y, m)
    return res


CHAMPS = ("t_dec", "jour", "X", "unite", "prix", "demi", "sec_avant_ferm", "fin_fenetre", "valide", "ecart_achat", "ecart_vente",
          "tp_achat", "sl_achat", "tp_vente", "sl_vente", "ret_achat", "ret_vente", "t_ech", "dep_achat", "dep_vente", "ns", "nt")


def _debut_mois_s(y: int, m: int) -> int:
    return int((_dt.date(y, m, 1) - _dt.date(1970, 1, 1)).days) * 86400


def charger(sym: str, debut: str, fin: str, scenario: str = "base", champs=CHAMPS, regard_controle: tuple | None = None) -> dict:
    """Concatène les mois [debut, fin] (AAAA-MM inclus) d'un indice. Renvoie un dictionnaire prêt pour
    labo.etiquettes.issue (clés mult_tp, mult_sl, horizons ajoutées).

    Zone scellée : refusée par le gardien. Zone de contrôle : refusée aussi, sauf si `regard_controle=(étape, motif)`
    est donné ; le regard est alors compté (il entre dans la correction du nombre d'essais)."""
    mois = mois_entre(debut, fin)
    fin_s = _debut_mois_s(*_mois_suivant(*mois[-1]))
    scelle.verifier(_debut_mois_s(*mois[0]), fin_s, f"jeu {VERSION} {sym} {debut} {fin}")
    if fin_s > scelle.debut_controle():
        if not regard_controle:
            raise PermissionError("zone de contrôle : lecture réservée aux portes (donner regard_controle=(étape, motif))")
        scelle.noter_regard_controle(int(regard_controle[0]), f"{regard_controle[1]} [{sym} {debut} → {fin}]")
    morceaux: dict[str, list] = {k: [] for k in champs}
    for (y, m) in mois_entre(debut, fin):
        ch = chemin(sym, y, m, scenario)
        if not ch.exists():
            continue
        z = np.load(ch)
        for k in champs:
            morceaux[k].append(z[k])
    if not morceaux[champs[0]]:
        raise FileNotFoundError(f"aucun mois du jeu {VERSION} pour {sym} entre {debut} et {fin}")
    res = {k: np.concatenate(v) for k, v in morceaux.items()}
    res.update({"mult_tp": MULT.copy(), "mult_sl": MULT.copy(), "horizons": HORIZONS.copy(), "noms": list(indicateurs.NOMS),
                "symbole": sym, "scenario": scenario})
    return res


def _travail(arg):
    sym, y, m, scenario, ecraser = arg
    try:
        return construire_mois(sym, y, m, scenario, ecraser)
    except PermissionError as e:
        return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "refus", "detail": str(e)}
    except Exception as e:                                             # un mois en panne n'arrête pas les autres
        return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "panne", "detail": repr(e)}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("construire")
    c.add_argument("symboles", nargs="+")
    c.add_argument("--debut", required=True, help="AAAA-MM")
    c.add_argument("--fin", required=True, help="AAAA-MM (inclus)")
    c.add_argument("--scenario", default="base")
    c.add_argument("--processus", type=int, default=1)
    c.add_argument("--ecraser", action="store_true")
    a = p.parse_args()
    taches = [(s, y, m, a.scenario, a.ecraser) for s in a.symboles for (y, m) in mois_entre(a.debut, a.fin)]
    pannes = 0
    if a.processus > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(a.processus) as pool:
            for r in pool.imap_unordered(_travail, taches):
                pannes += r["etat"] == "panne"
                if r["etat"] != "deja":
                    print(json.dumps(r, ensure_ascii=False), flush=True)
    else:
        for tache in taches:
            r = _travail(tache)
            pannes += r["etat"] == "panne"
            if r["etat"] != "deja":
                print(json.dumps(r, ensure_ascii=False), flush=True)
    print(f"FIN : {len(taches)} mois, {pannes} panne(s)", flush=True)
    return 1 if pannes else 0


if __name__ == "__main__":
    sys.exit(main())
