"""Lecture rapide des archives de ticks Exness (CSV dans un zip).

Format d'une ligne :
    "exness","USTEC","2026-11-01 23:00:08.894Z",28532.41,28534.51
Horodatage en UTC, à la milliseconde. Colonnes : bid puis ask.

Le lecteur est écrit avec numba pour traiter ~1 Go de CSV par seconde :
il renvoie trois tableaux (t_ms int64 depuis l'époque Unix, bid float64, ask float64).
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
from numba import njit

TAILLE_BLOC = 64 << 20  # 64 Mo décompressés par bloc


@njit(cache=True)
def _jours_depuis_epoque(a: int, m: int, j: int) -> int:
    # Algorithme civil -> jours (Howard Hinnant), valable pour le calendrier grégorien.
    a -= m <= 2
    ere = (a if a >= 0 else a - 399) // 400
    yoe = a - ere * 400
    mp = (m + 9) % 12
    doy = (153 * mp + 2) // 5 + j - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return ere * 146097 + doe - 719468


@njit(cache=True)
def _lire_bloc(buf, n, t, bid, ask, k0):
    """Analyse les lignes complètes de buf[:n]. Renvoie (nb_lignes_lues, octets_consommés, nb_erreurs)."""
    i = 0
    k = k0
    err = 0
    cap = t.shape[0]
    while i < n:
        # fin de ligne
        j = i
        while j < n and buf[j] != 10:
            j += 1
        if j >= n:
            break  # ligne incomplète : on s'arrête, le reste sera relu avec le bloc suivant
        if k >= cap:
            break
        # la ligne est buf[i:j]
        # on saute deux champs entre guillemets
        p = i
        nvirg = 0
        while p < j and nvirg < 2:
            if buf[p] == 44:
                nvirg += 1
            p += 1
        ok = True
        if p + 20 >= j or buf[p] != 34:
            ok = False
        if ok:
            q = p + 1
            # AAAA-MM-JJ HH:MM:SS(.fff)Z"
            if q + 19 > j:
                ok = False
        if ok:
            a = (buf[q] - 48) * 1000 + (buf[q + 1] - 48) * 100 + (buf[q + 2] - 48) * 10 + (buf[q + 3] - 48)
            mo = (buf[q + 5] - 48) * 10 + (buf[q + 6] - 48)
            jr = (buf[q + 8] - 48) * 10 + (buf[q + 9] - 48)
            hh = (buf[q + 11] - 48) * 10 + (buf[q + 12] - 48)
            mi = (buf[q + 14] - 48) * 10 + (buf[q + 15] - 48)
            ss = (buf[q + 17] - 48) * 10 + (buf[q + 18] - 48)
            q += 19
            ms = 0
            if q < j and buf[q] == 46:
                q += 1
                nd = 0
                while q < j and buf[q] >= 48 and buf[q] <= 57:
                    if nd < 3:
                        ms = ms * 10 + (buf[q] - 48)
                        nd += 1
                    q += 1
                while nd < 3:
                    ms *= 10
                    nd += 1
            # jusqu'à la virgule suivante
            while q < j and buf[q] != 44:
                q += 1
            if q >= j or a < 2000 or a > 2100 or mo < 1 or mo > 12 or jr < 1 or jr > 31 or hh > 23 or mi > 59 or ss > 60:
                ok = False
        if ok:
            q += 1
            # bid
            ent = 0
            nd = 0
            dec = 0
            vu_point = False
            while q < j and buf[q] != 44:
                c = buf[q]
                if c == 46:
                    vu_point = True
                elif c >= 48 and c <= 57:
                    ent = ent * 10 + (c - 48)
                    nd += 1
                    if vu_point:
                        dec += 1
                else:
                    ok = False
                q += 1
            if nd == 0 or q >= j:
                ok = False
            b = ent / (10.0 ** dec)
        if ok:
            q += 1
            ent = 0
            nd = 0
            dec = 0
            vu_point = False
            while q < j and buf[q] != 13:
                c = buf[q]
                if c == 46:
                    vu_point = True
                elif c >= 48 and c <= 57:
                    ent = ent * 10 + (c - 48)
                    nd += 1
                    if vu_point:
                        dec += 1
                else:
                    ok = False
                q += 1
            if nd == 0:
                ok = False
            aa = ent / (10.0 ** dec)
        if ok:
            jours = _jours_depuis_epoque(a, mo, jr)
            t[k] = ((jours * 24 + hh) * 60 + mi) * 60000 + ss * 1000 + ms
            bid[k] = b
            ask[k] = aa
            k += 1
        else:
            # l'en-tête ("Exness","Symbol",...) et les lignes abîmées arrivent ici
            err += 1
        i = j + 1
    return k, i, err


def lire_zip(chemin: str | Path, capacite_initiale: int = 4_000_000):
    """Lit tout un fichier mensuel. Renvoie (t_ms, bid, ask, nb_lignes_rejetées)."""
    chemin = Path(chemin)
    t = np.empty(capacite_initiale, np.int64)
    bid = np.empty(capacite_initiale, np.float64)
    ask = np.empty(capacite_initiale, np.float64)
    k = 0
    rejets = 0
    with zipfile.ZipFile(chemin) as z:
        noms = [i for i in z.infolist() if i.filename.lower().endswith(".csv")]
        if len(noms) != 1:
            raise ValueError(f"{chemin}: {len(noms)} fichiers CSV dans l'archive")
        # estimation de capacité : ~62 octets par ligne
        besoin = int(noms[0].file_size / 55) + 1024
        if besoin > t.shape[0]:
            t = np.empty(besoin, np.int64)
            bid = np.empty(besoin, np.float64)
            ask = np.empty(besoin, np.float64)
        with z.open(noms[0]) as fh:
            reste = b""
            while True:
                bloc = fh.read(TAILLE_BLOC)
                if not bloc:
                    break
                donnees = reste + bloc
                buf = np.frombuffer(donnees, dtype=np.uint8)
                k2, conso, err = _lire_bloc(buf, buf.shape[0], t, bid, ask, k)
                if k2 >= t.shape[0] and conso < buf.shape[0]:
                    # capacité insuffisante : on agrandit et on reprend
                    t = np.concatenate([t, np.empty(t.shape[0], np.int64)])
                    bid = np.concatenate([bid, np.empty(bid.shape[0], np.float64)])
                    ask = np.concatenate([ask, np.empty(ask.shape[0], np.float64)])
                    k = k2
                    reste = donnees[conso:]
                    rejets += err
                    continue
                k = k2
                rejets += err
                reste = donnees[conso:]
            if reste.strip():
                buf = np.frombuffer(reste + b"\n", dtype=np.uint8)
                k, _, err = _lire_bloc(buf, buf.shape[0], t, bid, ask, k)
                rejets += err
    return t[:k].copy(), bid[:k].copy(), ask[:k].copy(), rejets
