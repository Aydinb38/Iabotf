"""Conversion d'un mois de ticks Exness en barres d'une seconde (bid et ask) + contrôles de qualité.

Couche S1 (une ligne par seconde contenant au moins un tick) :
    sec : int64, secondes Unix (UTC) du début de la seconde
    bo, bh, bl, bc : bid ouverture / plus haut / plus bas / clôture, en centièmes de point (int32)
    ao, ah, al, ac : idem pour l'ask
    n  : nombre de ticks dans la seconde (uint16, plafonné à 65535)

Les prix Exness des indices ont 2 décimales au plus : le stockage en centièmes est exact
(contrôlé à chaque fichier ; si ce n'est pas le cas l'échelle passe à 1000 et c'est noté).

Contrôles (dans le fichier .json à côté) : ticks hors ordre, doublons exacts, spread nul ou négatif,
pics isolés (erreurs de cotation probables), trous de cotation, statistiques par heure.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

from labo.donnees.exness import lire_zip


@njit(cache=True)
def _filtrer(t, bid, ask, seuil_rel):
    """Marque les ticks à retirer. Renvoie (garder, nb_doublons, nb_spread_invalide, nb_pics)."""
    n = t.shape[0]
    garder = np.ones(n, np.bool_)
    ndoub = 0
    nsp = 0
    npic = 0
    for i in range(n):
        if not (ask[i] > bid[i]) or bid[i] <= 0.0:
            garder[i] = False
            nsp += 1
    # doublons exacts consécutifs
    for i in range(1, n):
        if t[i] == t[i - 1] and bid[i] == bid[i - 1] and ask[i] == ask[i - 1] and garder[i - 1]:
            garder[i] = False
            ndoub += 1
    # pics isolés : un tick qui s'écarte fortement du précédent ET du suivant, lesquels sont proches entre eux
    prec = -1
    for i in range(n):
        if not garder[i]:
            continue
        if prec >= 0:
            j = i + 1
            while j < n and not garder[j]:
                j += 1
            if j < n:
                m0 = 0.5 * (bid[prec] + ask[prec])
                m1 = 0.5 * (bid[i] + ask[i])
                m2 = 0.5 * (bid[j] + ask[j])
                d1 = abs(m1 - m0) / m0
                d2 = abs(m1 - m2) / m2
                d02 = abs(m2 - m0) / m0
                if d1 > seuil_rel and d2 > seuil_rel and d02 < 0.25 * min(d1, d2) and (t[j] - t[prec]) < 120000:
                    garder[i] = False
                    npic += 1
                    continue
        prec = i
    return garder, ndoub, nsp, npic


@njit(cache=True)
def _barres_s1(t, bid, ask, echelle):
    n = t.shape[0]
    # compte des secondes distinctes
    ns = 0
    dern = -1
    for i in range(n):
        s = t[i] // 1000
        if s != dern:
            ns += 1
            dern = s
    sec = np.empty(ns, np.int64)
    bo = np.empty(ns, np.int32)
    bh = np.empty(ns, np.int32)
    bl = np.empty(ns, np.int32)
    bc = np.empty(ns, np.int32)
    ao = np.empty(ns, np.int32)
    ah = np.empty(ns, np.int32)
    al = np.empty(ns, np.int32)
    ac = np.empty(ns, np.int32)
    nt = np.zeros(ns, np.uint16)
    k = -1
    dern = -1
    ecart_max = 0.0
    for i in range(n):
        s = t[i] // 1000
        xb = bid[i] * echelle
        xa = ask[i] * echelle
        b = np.int32(np.round(xb))
        a = np.int32(np.round(xa))
        e = abs(xb - b)
        if e > ecart_max:
            ecart_max = e
        e = abs(xa - a)
        if e > ecart_max:
            ecart_max = e
        if s != dern:
            k += 1
            dern = s
            sec[k] = s
            bo[k] = b
            bh[k] = b
            bl[k] = b
            ao[k] = a
            ah[k] = a
            al[k] = a
        else:
            if b > bh[k]:
                bh[k] = b
            if b < bl[k]:
                bl[k] = b
            if a > ah[k]:
                ah[k] = a
            if a < al[k]:
                al[k] = a
        bc[k] = b
        ac[k] = a
        if nt[k] < 65535:
            nt[k] += 1
    return sec, bo, bh, bl, bc, ao, ah, al, ac, nt, ecart_max


def convertir_mois(zip_path: str | Path, sortie_npz: str | Path, seuil_pic: float = 0.003, lecteur=None, source: str = "exness") -> dict:
    """Convertit un zip mensuel. Écrit sortie_npz et sortie_npz + '.json'. Renvoie le dictionnaire de contrôle.

    `lecteur` (facultatif) : fonction sans argument qui renvoie (t_ms UTC, bid, ask, lignes rejetées) ; par défaut
    le zip Exness est lu. Sert à convertir d'autres archives (Alpari) exactement de la même façon."""
    t0 = time.time()
    zip_path = Path(zip_path)
    sortie_npz = Path(sortie_npz)
    sortie_npz.parent.mkdir(parents=True, exist_ok=True)     # avant tout : un mois vide écrit aussi son fichier de contrôle
    t, bid, ask, rejets = lecteur() if lecteur is not None else lire_zip(zip_path)
    n_brut = int(t.shape[0])
    meta: dict = {"fichier": zip_path.name, "source": source, "ticks_bruts": n_brut, "lignes_rejetees": int(rejets)}
    if n_brut == 0:
        meta["vide"] = True
        sortie_npz.with_suffix(".json").write_text(json.dumps(meta))
        return meta
    dt = np.diff(t)
    hors_ordre = int((dt < 0).sum())
    if hors_ordre:
        ordre = np.argsort(t, kind="stable")
        t, bid, ask = t[ordre], bid[ordre], ask[ordre]
    garder, ndoub, nsp, npic = _filtrer(t, bid, ask, seuil_pic)
    if not garder.all():
        t, bid, ask = t[garder], bid[garder], ask[garder]
    if t.shape[0] == 0:
        # le filtre a tout retiré : même sort qu'un mois vide (aucune couche écrite, contrôle « vide »)
        meta.update({"vide": True, "ticks_gardes": 0, "hors_ordre": hors_ordre, "doublons_exacts": int(ndoub),
                     "spread_invalide": int(nsp), "pics_retires": int(npic)})
        sortie_npz.with_suffix(".json").write_text(json.dumps(meta))
        return meta
    # échelle : 2 décimales attendues
    echelle = 100.0
    sec, bo, bh, bl, bc, ao, ah, al, ac, nt, ecart = _barres_s1(t, bid, ask, echelle)
    if ecart > 1e-6:
        echelle = 1000.0
        sec, bo, bh, bl, bc, ao, ah, al, ac, nt, ecart = _barres_s1(t, bid, ask, echelle)
    sortie_npz.parent.mkdir(parents=True, exist_ok=True)
    tmp = sortie_npz.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, sec=sec, bo=bo, bh=bh, bl=bl, bc=bc, ao=ao, ah=ah, al=al, ac=ac, n=nt,
                        echelle=np.array([echelle]))
    tmp.replace(sortie_npz)
    # statistiques
    sp = ask - bid
    dt = np.diff(t)
    heures = (t // 3600000) % 24
    par_heure = {}
    for h in range(24):
        m = heures == h
        if m.any():
            par_heure[str(h)] = {"ticks": int(m.sum()), "spread_median": float(np.median(sp[m])),
                                 "spread_moyen": float(sp[m].mean())}
    trous = np.where(dt > 120000)[0]
    meta.update({
        "ticks_gardes": int(t.shape[0]), "hors_ordre": hors_ordre, "doublons_exacts": int(ndoub),
        "spread_invalide": int(nsp), "pics_retires": int(npic), "echelle": echelle,
        "ecart_arrondi_max": float(ecart), "secondes": int(sec.shape[0]),
        "premier_ms": int(t[0]), "dernier_ms": int(t[-1]),
        "spread_median": float(np.median(sp)), "spread_moyen": float(sp.mean()),
        "spread_p99": float(np.percentile(sp, 99)), "spread_max": float(sp.max()),
        "prix_min": float(bid.min()), "prix_max": float(ask.max()),
        "dt_median_ms": float(np.median(dt)) if dt.size else None,
        "nb_trous_2min": int(trous.shape[0]),
        "trous": [[int(t[i]), int(t[i + 1])] for i in trous[:400]],
        "par_heure": par_heure, "duree_s": round(time.time() - t0, 1),
    })
    sortie_npz.with_suffix(".json").write_text(json.dumps(meta))
    return meta


if __name__ == "__main__":
    m = convertir_mois(sys.argv[1], sys.argv[2])
    print({k: v for k, v in m.items() if k not in ("trous", "par_heure")})
