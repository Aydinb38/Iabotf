"""Les boucles de reference du laboratoire : normalisation, reseau a couches, GRU, LSTM, convolutions, bloc d'attention.

C'est TOUJOURS cette boucle qui donne le score, au laboratoire comme dans le robot ; jamais la bibliotheque d'entrainement.
Chaque fonction a son jumeau MQL5 dans Reseaux.mqh : memes operations, meme ordre, tout en float64 (egalite au bit pres).

Rangement des poids d'une couche : entree par entree (poids[j*ns+k] relie l'entree j au neurone k). On part du biais et on ajoute les
entrees dans l'ordre 0, 1, 2... Chaque neurone recoit la meme suite d'additions qu'avec la boucle « neurone par neurone », donc les
memes bits ; mais le processeur peut traiter plusieurs neurones a la fois, sans changer l'ordre des additions d'un neurone.
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit

from ..export_modele.fonctions_portables import exp_portable

ACTIVATIONS = ("redresseur", "redresseur_fuite", "tanh", "sigmoide")      # le numero est la place dans cette liste
FUITE = 0.01                 # pente du redresseur a fuite pour les nombres negatifs
NEGLIGEABLE = 1e-9           # echelle si petite devant le centre qu'elle n'est que du bruit d'arrondi : la colonne est traitee comme constante
PLUS_GRAND = float(np.finfo(np.float64).max)
EPSILON = 1e-5               # ajoute a la variance dans la normalisation interne du bloc d'attention


# --- normalisation (question 2) ---------------------------------------------------------------------------------
@njit(error_model="numpy")
def normaliser(x, centre, echelle, borne):
    """(x-centre)/echelle, coupe entre -borne et +borne ; absent (NaN) ou infini : 0, c'est-a-dire la valeur centrale."""
    z = np.empty(x.shape)
    for i in range(x.shape[0]):
        for j in range(x.shape[1]):
            v = x[i, j]
            if not (v >= -PLUS_GRAND and v <= PLUS_GRAND):
                z[i, j] = 0.0
            else:
                t = (v - centre[j]) / echelle[j]
                z[i, j] = -borne if t < -borne else (borne if t > borne else t)
    return z


@njit(error_model="numpy")
def temoins_absence(x, colonnes):
    """Une entree de plus par colonne choisie : 1 si la valeur est absente (NaN ou infinie), 0 sinon."""
    z = np.empty((x.shape[0], colonnes.size))
    for i in range(x.shape[0]):
        for j in range(colonnes.size):
            v = x[i, colonnes[j]]
            z[i, j] = 0.0 if (v >= -PLUS_GRAND and v <= PLUS_GRAND) else 1.0
    return z


def apprendre_normalisation(x, robuste: bool = False):
    """(centre, echelle) appris sur les lignes d'ENTRAINEMENT seulement, valeurs absentes ecartees. robuste : mediane et ecart entre
    quartiles divise par 1.349 (vaut l'ecart-type pour une cloche). Appris une fois et ecrit en constantes : la facon de les calculer n'a
    pas besoin d'etre portee.
    Echelle 1 si la colonne est vide ; constante (plus grand == plus petit : l'ecart-type calcule d'une colonne de 1.1 vaut 2e-16, pas 0) ;
    ou d'echelle negligeable devant le centre. Centre ou echelle infinis (valeurs demesurees non ecartees) : refus."""
    v = np.where(np.isfinite(x), x, np.nan)
    vide = np.isnan(v).all(axis=0)
    v[:, vide] = 0.0
    if robuste:
        q1, centre, q3 = np.nanpercentile(v, [25, 50, 75], axis=0)
        echelle = (q3 - q1) / 1.349
    else:
        centre, echelle = np.nanmean(v, axis=0), np.nanstd(v, axis=0)
    if not (np.isfinite(centre).all() and np.isfinite(echelle).all()):
        raise ValueError("centre ou echelle infinis : ecarter les valeurs demesurees avant d'apprendre la normalisation")
    bas, haut = np.nanmin(v, axis=0), np.nanmax(v, axis=0)
    centre = np.where(bas == haut, bas, centre)
    return centre, np.where((bas == haut) | (echelle <= NEGLIGEABLE * np.abs(centre)), 1.0, echelle)


# --- briques ------------------------------------------------------------------------------------------------------
@njit(error_model="numpy")
def couche(e, de, ne, w, pw, r, dr, ns):
    """r[k] += somme des w*e, dans l'ordre des entrees ; r contient deja le biais. Les numeros de case sont donnes sans signe
    (uintp) : numba n'a plus a verifier s'ils sont negatifs et calcule jusqu'a quatre fois plus vite, avec les memes bits."""
    for j in range(ne):
        x = e[de + j]
        q = pw + j * ns
        for k in range(ns):
            r[np.uintp(dr + k)] += w[np.uintp(q + k)] * x


@njit(error_model="numpy")
def activer(r, d, n, act):
    for k in range(d, d + n):
        t = r[k]
        if act == 0:
            r[k] = t if t > 0.0 else 0.0
        elif act == 1:
            r[k] = t if t > 0.0 else FUITE * t
        elif act == 2:
            r[k] = 1.0 - 2.0 / (exp_portable(2.0 * t) + 1.0)
        elif act == 3:
            r[k] = 1.0 / (1.0 + exp_portable(-t))


# --- reseau a couches (question 1) ----------------------------------------------------------------------------------
@njit(error_model="numpy")
def reseau(z, tailles, act, poids, biais):
    """Score brut de chaque ligne de z (entrees deja normalisees). tailles = (entrees, couches cachees..., 1)."""
    s = np.empty(z.shape[0])
    large = 0
    for c in range(tailles.size):
        large = max(large, tailles[c])
    e, r = np.empty(large), np.empty(large)
    nc = tailles.size - 1
    for i in range(z.shape[0]):
        for j in range(tailles[0]):
            e[j] = z[i, j]
        p = b = 0
        for c in range(nc):
            ne, ns = tailles[c], tailles[c + 1]
            for k in range(ns):
                r[k] = biais[b + k]
            couche(e, 0, ne, poids, p, r, 0, ns)
            p += ne * ns
            b += ns
            if c < nc - 1:
                activer(r, 0, ns, act)
            for k in range(ns):
                e[k] = r[k]
        s[i] = e[0]
    return s


# --- cellules a memoire (question 3) : la fenetre i va des lignes i*pas a i*pas+T-1 de z ; l'etat repart de zero a chaque fenetre ---------
@njit(error_model="numpy")
def gru(z, n, pas, T, H, W, U, B, ws, bs):
    """Portes dans l'ordre z, r, n. n = tanh(W x + U (r*h) + b) ; h = (1-z)*n + z*h."""
    F = z.shape[1]
    s = np.empty(n)
    h, pz, pr, pn, rh, x = np.empty(H), np.empty(H), np.empty(H), np.empty(H), np.empty(H), np.empty(F)
    FH, HH = F * H, H * H
    for i in range(n):
        for k in range(H):
            h[k] = 0.0
        for t in range(T):
            for j in range(F):
                x[j] = z[i * pas + t, j]
            for k in range(H):
                pz[k] = B[k]
                pr[k] = B[H + k]
                pn[k] = B[2 * H + k]
            couche(x, 0, F, W, 0, pz, 0, H)
            couche(h, 0, H, U, 0, pz, 0, H)
            couche(x, 0, F, W, FH, pr, 0, H)
            couche(h, 0, H, U, HH, pr, 0, H)
            activer(pz, 0, H, 3)
            activer(pr, 0, H, 3)
            for k in range(H):
                rh[k] = pr[k] * h[k]
            couche(x, 0, F, W, 2 * FH, pn, 0, H)
            couche(rh, 0, H, U, 2 * HH, pn, 0, H)
            activer(pn, 0, H, 2)
            for k in range(H):
                h[k] = (1.0 - pz[k]) * pn[k] + pz[k] * h[k]
        r = bs[0]
        for k in range(H):
            r += ws[k] * h[k]
        s[i] = r
    return s


@njit(error_model="numpy")
def lstm(z, n, pas, T, H, W, U, B, ws, bs):
    """Portes dans l'ordre i (entree), o (sortie), f (oubli), c (candidat). c = f*c + i*cand ; h = o*tanh(c)."""
    F = z.shape[1]
    s = np.empty(n)
    h, c, g, x = np.empty(H), np.empty(H), np.empty(4 * H), np.empty(F)
    FH, HH = F * H, H * H
    for i in range(n):
        for k in range(H):
            h[k] = 0.0
            c[k] = 0.0
        for t in range(T):
            for j in range(F):
                x[j] = z[i * pas + t, j]
            for k in range(4 * H):
                g[k] = B[k]
            for q in range(4):
                couche(x, 0, F, W, q * FH, g, q * H, H)
                couche(h, 0, H, U, q * HH, g, q * H, H)
            activer(g, 0, 3 * H, 3)
            activer(g, 3 * H, H, 2)
            for k in range(H):
                c[k] = g[2 * H + k] * c[k] + g[k] * g[3 * H + k]
                h[k] = c[k]
            activer(h, 0, H, 2)
            for k in range(H):
                h[k] = g[H + k] * h[k]
        r = bs[0]
        for k in range(H):
            r += ws[k] * h[k]
        s[i] = r
    return s


# --- convolutions (question 3) ---------------------------------------------------------------------------------------
@njit(error_model="numpy")
def convolutions(z, n, pas, T, C, K, dil, W, B, ws, bs):
    """Couches de convolution qui ne regardent que le passe (zeros avant le debut de la fenetre), K points espaces de dil[c], redresseur,
    plus l'entree de la couche a partir de la deuxieme (raccourci). Resume : derniere position puis moyenne sur la fenetre."""
    F = z.shape[1]
    s = np.empty(n)
    a, r = np.empty(T * max(F, C)), np.empty(T * C)
    for i in range(n):
        for t in range(T):
            for j in range(F):
                a[t * F + j] = z[i * pas + t, j]
        ne, p = F, 0
        for c in range(dil.size):
            for t in range(T):
                for k in range(C):
                    r[t * C + k] = B[c * C + k]
                for q in range(K):
                    u = t - q * dil[c]
                    if u >= 0:
                        couche(a, u * ne, ne, W, p + q * ne * C, r, t * C, C)
            activer(r, 0, T * C, 0)
            if c > 0:
                for k in range(T * C):
                    r[k] = a[k] + r[k]
            for k in range(T * C):
                a[k] = r[k]
            p += K * ne * C
            ne = C
        v = bs[0]
        for k in range(C):
            v += ws[k] * a[(T - 1) * C + k]
        for k in range(C):
            m = 0.0
            for t in range(T):
                m += a[t * C + k]
            v += ws[C + k] * (m / T)
        s[i] = v
    return s


# --- bloc d'attention (question 3) -----------------------------------------------------------------------------------
@njit(error_model="numpy")
def norme_interne(h, T, D, g, dg, a):
    """Chaque pas est centre et reduit sur ses D valeurs, puis multiplie par g[dg+k] et decale de g[dg+D+k]."""
    for t in range(T):
        m = 0.0
        for k in range(D):
            m += h[t * D + k]
        m = m / D
        v = 0.0
        for k in range(D):
            e = h[t * D + k] - m
            v += e * e
        e = math.sqrt(v / D + EPSILON)
        for k in range(D):
            a[t * D + k] = (h[t * D + k] - m) / e * g[dg + k] + g[dg + D + k]


@njit(error_model="numpy")
def attention(z, n, pas, T, D, M, WE, P, WQ, WO, W1, B1, W2, B2, G, ws, bs):
    """Entrees projetees sur D valeurs plus une position apprise ; M tetes d'attention ; petit reseau 2D ; moyenne sur la fenetre."""
    F, L = z.shape[1], D // M
    s = np.empty(n)
    x, h, a, qkv, o, r = np.empty(F), np.empty(T * D), np.empty(T * D), np.empty(3 * T * D), np.empty(T * D), np.empty(2 * D)
    p = np.empty(T)
    rac, DD, TD = math.sqrt(float(L)), D * D, T * D
    for i in range(n):
        for t in range(T):
            for j in range(F):
                x[j] = z[i * pas + t, j]
            for k in range(D):
                h[t * D + k] = P[t * D + k]
            couche(x, 0, F, WE, 0, h, t * D, D)
        norme_interne(h, T, D, G, 0, a)
        for k in range(3 * TD):
            qkv[k] = 0.0
        for t in range(T):
            for q in range(3):
                couche(a, t * D, D, WQ, q * DD, qkv, q * TD + t * D, D)
        for k in range(TD):
            o[k] = 0.0
        for m in range(M):
            for t in range(T):
                haut = 0.0
                for u in range(T):
                    v = 0.0
                    for k in range(m * L, (m + 1) * L):
                        v += qkv[t * D + k] * qkv[TD + u * D + k]
                    v = v / rac
                    p[u] = v
                    if u == 0 or v > haut:
                        haut = v
                total = 0.0
                for u in range(T):
                    p[u] = exp_portable(p[u] - haut)
                    total += p[u]
                for u in range(T):
                    v = p[u] / total
                    for k in range(m * L, (m + 1) * L):
                        o[t * D + k] += v * qkv[2 * TD + u * D + k]
        for t in range(T):
            couche(o, t * D, D, WO, 0, h, t * D, D)
        norme_interne(h, T, D, G, 2 * D, a)
        for t in range(T):
            for k in range(2 * D):
                r[k] = B1[k]
            couche(a, t * D, D, W1, 0, r, 0, 2 * D)
            activer(r, 0, 2 * D, 0)
            for k in range(D):
                h[t * D + k] += B2[k]
            couche(r, 0, 2 * D, W2, 0, h, t * D, D)
        norme_interne(h, T, D, G, 4 * D, a)
        v = bs[0]
        for k in range(D):
            m2 = 0.0
            for t in range(T):
                m2 += a[t * D + k]
            v += ws[k] * (m2 / T)
        s[i] = v
    return s
