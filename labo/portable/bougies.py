"""Les bougies d'une minute, reconstruites tick par tick comme le fera le robot. Jumeau MQL5 : Bougies.mqh.

Ce que fait le laboratoire (labo/donnees/convertir.py puis labo/barres.py), et donc ce que fait ce fichier :
  - un tick au spread nul ou negatif, un doublon exact du tick precedent et un pic isole (il s'ecarte de plus de 0,3 % du tick d'avant
    ET du tick d'apres, qui se ressemblent) ne comptent pas ; pour juger un pic il faut le tick suivant : un tick attend donc le suivant ;
  - les prix sont des entiers (centiemes de point) ; prix milieu = (bid + ask) / 2 ;
  - ATTENTION : le plus haut d'une SECONDE est (plus grand bid + plus grand ask) / 2, meme si ces deux prix ne sont pas arrives ensemble ;
    le plus haut de la minute est le plus grand de ces hauts de seconde (de meme pour le plus bas) ;
  - une bougie n'existe que si un tick garde est arrive dans la minute.

QUAND UNE BOUGIE EST-ELLE FINIE ? A l'arrivee du premier tick valable (spread positif, pas un doublon) d'une minute suivante. Ce tick est
aussi l'instant de decision, et son prix milieu est l'ouverture o[j] de la nouvelle bougie. C'est la convention du laboratoire (decision a
l'ouverture de la bougie suivante, connaissant les bougies d'avant). Jamais d'horloge, jamais de bougie finie « parce que l'heure tourne ».

UNE EXCEPTION, LE TICK SUSPECT : si ce premier tick s'ecarte de plus de 0,3 % du dernier tick garde (vieux de moins de 120 s), il peut etre un
pic, et seul le tick suivant le dira. Le robot ne decide pas dessus : il attend le tick suivant. Ainsi il ne decide JAMAIS sur un prix que le
laboratoire a retire, et l'ouverture lue est toujours celle du laboratoire. Prix a payer : la decision arrive un tick plus tard
(« retardees ») ; et si le tick suivant est deja dans une autre minute, il n'y a pas de decision pour cette bougie d'un seul tick.

Avec chaque bougie : n ticks gardes ; hau et bai, nombre de fois ou le prix milieu a monte ou baisse d'un tick au suivant DANS la minute (le
premier tick n'est compare a rien : la bougie ne depend que de ses propres ticks) ; sm, sx, sd spread moyen, plus grand, dernier (points).

LA CLOTURE PROVISOIRE (cp, tj), pour le SECOND INDICE. A l'instant de decision, le dernier tick recu du second indice n'a pas encore de suivant.
S'il est suspect (meme regle : plus de 0,3 % d'ecart avec le dernier tick garde, vieux de moins de 120 s), le laboratoire saura plus tard s'il faut
le garder ; le robot ne le sait pas. UNE SEULE REGLE DES DEUX COTES : ce tick ne compte pas tant qu'un tick suivant ne l'a pas juge.
    tj  debut de la minute du tick qui a juge le dernier tick de la bougie, s'il etait suspect ; sinon l'heure de la bougie (rien a attendre) ;
        JAMAIS si les ticks finissent avant ce jugement ;
    cp  cloture sans ce tick suspect : celle que l'on connaissait avant le jugement ; manquante si la bougie n'existait pas encore sans lui.
Une decision a l'ouverture de la minute m lit donc c si tj < m, et cp sinon (primitives.vue). Dans le robot, `Apercu` applique la regle aux ticks.
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit

from .primitives import BRUTES

SEUIL_PIC = 0.003
PIC_MAX_MS = 120000
JAMAIS = 1 << 40           # une heure tres lointaine, exacte en float64
COMPTES = ("doublons", "spreads_invalides", "pics", "desordre", "decisions_retardees")


@njit(error_model="numpy")
def _reconstruire(t, bid, ask, echelle, fermer, B, P, D, Q, I, X):
    """B (m, 5) entiers t n hau bai tj ; P (m, 8) prix o h l c, spreads sm sx sd, cloture provisoire cp ; D, Q, I minutes, prix (x 2 x echelle) et heures
    vraies (ms) des decisions ; X comptes. Rend (nombre de bougies, nombre de decisions)."""
    a_brut, bt, bb, ba, bgarde = False, 0, 0.0, 0.0, False                # dernier tick recu
    a_attente, at, ab, aa = False, 0, 0.0, 0.0                            # tick qui attend le suivant
    a_prec, pt, pm = False, 0, 0.0                                        # dernier tick garde
    minute, seconde, derniere_minute = -1, -1, -1
    so = sh = sl = sc = bh = ah = bl = al = 0
    n = hau = bai = som = smax = sder = 0
    nb = nd = 0
    doute, avant, juge = False, 0, 0                                      # dernier tick de la bougie : suspect ? cloture sans lui, qui le juge
    double_echelle = 2.0 * echelle
    N = t.shape[0]
    for i in range(N + 1):
        fin = i == N
        if fin and not fermer:
            break
        valable = False
        if not fin:
            if a_brut and t[i] < bt:                                      # jamais dans les fichiers du laboratoire (ils sont tries)
                X[3] += 1
                continue
            garde = ask[i] > bid[i] and bid[i] > 0.0
            if not garde:
                X[1] += 1
            if a_brut and t[i] == bt and bid[i] == bb and ask[i] == ba and bgarde:
                if garde:
                    X[0] += 1
                garde = False
            a_brut, bt, bb, ba, bgarde = True, t[i], bid[i], ask[i], garde
            valable = garde
        if a_attente and (valable or fin):
            pic = False
            m1 = 0.5 * (ab + aa)
            juge = JAMAIS if fin else t[i] // 60000 * 60
            doute = juge != at // 60000 * 60 and a_prec and at - pt < PIC_MAX_MS and abs(m1 - pm) / pm > SEUIL_PIC
            avant = sc if minute >= 0 else -1
            if a_prec and valable:
                m2 = 0.5 * (bid[i] + ask[i])
                d1 = abs(m1 - pm) / pm
                d2 = abs(m1 - m2) / m2
                d02 = abs(m2 - pm) / pm
                pic = d1 > SEUIL_PIC and d2 > SEUIL_PIC and d02 < 0.25 * (d1 if d1 < d2 else d2) and t[i] - pt < PIC_MAX_MS
            if pic:
                X[2] += 1
            else:
                a_prec, pt, pm = True, at, m1
                b = int(math.floor(ab * echelle + 0.5))                   # --- le tick entre dans sa bougie
                a = int(math.floor(aa * echelle + 0.5))
                s = at // 1000
                if minute < 0:
                    minute = s // 60
                    so = sh = sl = a + b
                    n = hau = bai = som = smax = 0
                    seconde = -1
                if s != seconde:
                    if seconde >= 0:
                        sh = bh + ah if bh + ah > sh else sh
                        sl = bl + al if bl + al < sl else sl
                    seconde = s
                    bh = bl = b
                    ah = al = a
                else:
                    bh = b if b > bh else bh
                    ah = a if a > ah else ah
                    bl = b if b < bl else bl
                    al = a if a < al else al
                if n > 0:
                    if a + b > sc:
                        hau += 1
                    elif a + b < sc:
                        bai += 1
                sc = a + b
                n += 1
                sder = a - b
                som += sder
                smax = sder if sder > smax else smax
        if valable:
            a_attente, at, ab, aa = True, t[i], bid[i], ask[i]
        nouvelle = t[i] // 60000 if valable else -1
        if minute >= 0 and (fin or (valable and nouvelle != minute)):     # --- la bougie est finie
            sh = bh + ah if bh + ah > sh else sh
            sl = bl + al if bl + al < sl else sl
            B[nb, 0], B[nb, 1], B[nb, 2], B[nb, 3], B[nb, 4] = minute * 60, n, hau, bai, juge if doute else minute * 60
            P[nb, 0], P[nb, 1], P[nb, 2], P[nb, 3] = so / double_echelle, sh / double_echelle, sl / double_echelle, sc / double_echelle
            P[nb, 4], P[nb, 5], P[nb, 6] = som / (n * echelle), smax / echelle, sder / echelle
            P[nb, 7] = sc / double_echelle if not doute else (avant / double_echelle if avant >= 0 else np.nan)
            nb += 1
            minute = -1
        if valable and nouvelle != derniere_minute:                       # --- pas encore de decision dans cette minute
            if minute >= 0:                                               # son premier tick etait suspect ; il vient d'etre garde
                D[nd], Q[nd], I[nd] = nouvelle * 60, so, t[i]
                nd += 1
                X[4] += 1
                derniere_minute = nouvelle
            else:
                suspect = a_prec and t[i] - pt < PIC_MAX_MS and abs(0.5 * (bid[i] + ask[i]) - pm) / pm > SEUIL_PIC
                if not suspect:
                    D[nd], I[nd] = nouvelle * 60, t[i]
                    Q[nd] = int(math.floor(bid[i] * echelle + 0.5)) + int(math.floor(ask[i] * echelle + 0.5))
                    nd += 1
                    derniere_minute = nouvelle
    return nb, nd


def depuis_ticks(t_ms, bid, ask, echelle: float = 100.0, fermer: bool = True, fonction=_reconstruire):
    """(bougies : colonnes BRUTES ; decisions : minute, ouverture, et heure vraie en ms du tick qui la declenche ; comptes)."""
    t_ms = np.ascontiguousarray(t_ms, np.int64)
    m = int((np.diff(t_ms // 60000) != 0).sum()) + 2 if t_ms.size else 1
    B, P, X = np.zeros((m, 5), np.int64), np.zeros((m, 8)), np.zeros(len(COMPTES), np.int64)
    D, Q, I = (np.zeros(m, np.int64) for _ in range(3))
    nb, nd = fonction(t_ms, np.ascontiguousarray(bid, np.float64), np.ascontiguousarray(ask, np.float64), float(echelle), fermer, B, P, D, Q, I, X)
    b = {k: B[:nb, i].copy() for i, k in enumerate(("t", "n", "hau", "bai", "tj"))} | {k: P[:nb, i].copy() for i, k in enumerate(("o", "h", "l", "c", "sm", "sx", "sd", "cp"))}
    return {k: b[k] for k in BRUTES}, {"t": D[:nd].copy(), "o": Q[:nd] / (2.0 * echelle), "ms": I[:nd].copy()}, dict(zip(COMPTES, map(int, X)))


def assembler(morceaux: list) -> dict:
    """Met des mois bout a bout. Un tick suspect en toute fin de mois est juge par le mois suivant : au plus tard a sa premiere bougie."""
    b = {k: np.concatenate([m[k] for m in morceaux]) for k in BRUTES}
    attente = np.flatnonzero(b["tj"][:-1] == JAMAIS)
    b["tj"][attente] = b["t"][attente + 1]
    return b


def du_laboratoire(sym: str, mois: list, motif: str = "") -> dict:
    """Bougies completes (spreads, hausses et baisses comprises) de vrais mois [(annee, mois), ...], lues par labo/donnees/acces.py, un mois
    a la fois. La couche d'une seconde du laboratoire ne garde ni les hausses, ni les baisses, ni les clotures provisoires : il faut relire les
    ticks, pour le second indice aussi."""
    from labo.donnees import acces
    r = []
    for y, m in mois:
        t, bid, ask, _ = acces.lire_ticks(sym, y, m, motif or f"socle portable : bougies {sym} {y}-{m:02d}")
        r.append(depuis_ticks(t, bid, ask)[0])
    return assembler(r)
