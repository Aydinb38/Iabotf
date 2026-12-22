"""Les primitives : des fonctions courtes, chacune ecrite deux fois (ici et dans Primitives.mqh), meme suite d'operations.

INSTANT DE DECISION. Une primitive est calculee a l'ouverture de la bougie j. Elle lit les bougies finies (i <= j-1) et, de la bougie
j, seulement l'heure t[j] et le prix d'ouverture o[j]. Rien d'autre.

REGLE DES TROUS (une seule, pour toutes les primitives).
  1. Une fenetre compte des BOUGIES : « les K dernieres bougies finies », quel que soit le temps qu'elles couvrent. Une minute sans
     tick n'a pas de bougie et n'est jamais inventee.
  2. Une variation entre deux bougies voisines separees de plus de TROU_MAX_S secondes n'est pas une variation d'une minute : elle ne
     compte pas dans une volatilite (primitives vol_*). Il faut au moins la moitie de variations comptees, sinon valeur manquante.
  3. Quand il faut un prix « a telle heure » (veille a la meme minute, second indice), c'est la derniere bougie connue a cette heure,
     vieille d'au plus AGE_MAX minutes ; sinon elle manque. Pour le second indice, « connue » veut dire connue a l'instant de decision : son
     dernier tick ne compte pas s'il est suspect et pas encore juge par un tick suivant (colonnes cp et tj, voir bougies.py et `vue`).
  4. Une « journee precedente » est une journee de seance qui a au moins une bougie ; les jours sans cotation ne comptent pas.

HISTORIQUE. Quand l'historique manque, la valeur est manquante (NaN), jamais calculee sur moins. La journee de la toute premiere
bougie du tableau est peut-etre tronquee : elle n'est jamais utilisee comme une journee entiere. HISTORIQUE donne, pour chaque
primitive, (journees precedentes entieres, bougies avant elles) ; voir `historique` dans variables.py.

Toute valeur rendue est finie ou manquante : un infini devient NaN. Les diviseurs nuls sont testes ; la valeur neutre est ecrite.
"""
from __future__ import annotations

from collections import namedtuple

import numpy as np
from numba import njit

from labo.experiences.export_modele.fonctions_portables import log_portable

from . import heures

portable = njit(error_model="numpy")
NAN = np.nan
TROU_MAX_S = 180
AGE_MAX = 10             # minutes
TOURS = 10               # moyenne exponentielle : recalculee sur TOURS fois sa fenetre
PLAFOND = 25.0           # carre d'une variation : au plus PLAFOND fois la variance courante
RECUL = 6                # recherche de la derniere seance principale : au plus RECUL journees

# bougies : t debut de la minute (UTC, s) ; o h l c prix milieu ; n ticks ; hau, bai hausses et baisses du prix milieu dans la minute ;
# sm, sx, sd spread moyen, plus grand, dernier (points) ; cp, tj cloture provisoire et minute ou elle cesse de l'etre (bougies.py), lues
# seulement dans le second indice. Le reste se deduit de la bougie i et de la bougie i-1 seulement :
# r variation logarithmique c[i-1] -> c[i] ; jour, mj journee et minute de seance ; ph, ms phase et minute de la seance principale.
BRUTES = ("t", "o", "h", "l", "c", "n", "hau", "bai", "sm", "sx", "sd", "cp", "tj")
ENTIERES = ("t", "n", "hau", "bai", "tj")
Serie = namedtuple("Serie", ("ind", *BRUTES, "r", "jour", "mj", "ph", "ms"))


@portable
def ecart_log(a, b):
    """log(a / b) ; manquant si l'un des deux prix n'est pas positif."""
    if not (a > 0.0 and b > 0.0):
        return NAN
    return log_portable(a / b)


@portable
def propre(x):
    return x if x - x == 0.0 else NAN


@portable
def deduire(ind, t, c, i):
    """Colonnes deduites de la bougie i (et de la precedente pour r)."""
    r = ecart_log(c[i], c[i - 1]) if i > 0 else NAN
    return (r, heures.journee(t[i]), heures.seconde_journee(t[i]) // 60, heures.phase_seance(ind, t[i]), heures.minute_seance(ind, t[i]))


@portable
def _completer(ind, t, c, r, jour, mj, ph, ms):
    for i in range(t.shape[0]):
        r[i], jour[i], mj[i], ph[i], ms[i] = deduire(ind, t, c, i)


def serie(ind: int, b: dict) -> Serie:
    """b : les colonnes BRUTES (bougies.py). ind : heures.numero(indice)."""
    n = len(b["t"])
    col = {k: np.ascontiguousarray(b[k], np.int64 if k in ENTIERES else np.float64) for k in BRUTES}
    d = [np.empty(n), *(np.empty(n, np.int64) for _ in range(4))]
    _completer(ind, col["t"], col["c"], *d)
    return Serie(ind, *(col[k] for k in BRUTES), *d)


def vide() -> Serie:
    return serie(0, {k: np.zeros(0) for k in BRUTES})


# -------------------------------------------------------------------------------------------------------- recherches
@portable
def premier(v, a, b, x):
    """Premier i de [a, b) tel que v[i] >= x ; b s'il n'y en a pas (v croissant sur [a, b))."""
    while a < b:
        m = (a + b) // 2
        if v[m] < x:
            a = m + 1
        else:
            b = m
    return a


@portable
def debut_bloc(S, j, genre):
    """Premiere bougie de la journee en cours (genre 0) ou de la seance principale en cours (genre 1). -1 : hors seance, ou debut
    de journee inconnu (la journee est la premiere du tableau). Le resultat peut etre j : la bougie qui s'ouvre."""
    a = premier(S.jour, 0, j, S.jour[j])
    if a == 0:
        return -1
    if genre == 0:
        return a
    if S.ph[j] != 1:
        return -1
    return premier(S.ph, a, j, 1)


@portable
def journees_connues(S, j, maximum):
    """Nombre de journees precedentes entieres du tableau, au plus `maximum` : le robot refuse de decider s'il en manque."""
    b = debut_bloc(S, j, 0)
    if b < 0:
        return -1
    n = 0
    while n < maximum:
        b = premier(S.jour, 0, b, S.jour[b - 1])
        if b == 0:
            break
        n += 1
    return n


@portable
def valeur(S, i, col):
    """Colonne choisie : 0 cloture, 1 etendue, 2 ticks, 3 spread moyen."""
    if col == 0:
        return S.c[i]
    if col == 1:
        return S.h[i] - S.l[i]
    if col == 2:
        return float(S.n[i])
    return S.sm[i]


# --------------------------------------------------------------------------------------------------- fenetres de prix
@portable
def moyenne(S, j, K):
    if j - K < 0:
        return NAN
    s = 0.0
    for i in range(j - K, j):
        s += S.c[i]
    return propre(s / float(K))


@portable
def ecart_type(S, j, K):
    m = moyenne(S, j, K)
    if m != m:
        return NAN
    s = 0.0
    for i in range(j - K, j):
        s += (S.c[i] - m) * (S.c[i] - m)
    return propre(np.sqrt(s / float(K)))


@portable
def score_z(S, j, K):
    """(prix - moyenne) / ecart-type des K dernieres clotures ; 0 si l'ecart-type est nul."""
    e = ecart_type(S, j, K)
    if e != e:
        return NAN
    return propre((S.o[j] - moyenne(S, j, K)) / e) if e > 0.0 else 0.0


@portable
def variation(S, j, u, k):
    """log(prix / cloture il y a k+1 bougies) / (u x racine(k)) ; k = 0 : depuis la derniere cloture."""
    if j - 1 - k < 0 or not u > 0.0:
        return NAN
    d = np.sqrt(float(k)) if k > 0 else 1.0
    return propre(ecart_log(S.o[j], S.c[j - 1 - k]) / (u * d))


@portable
def plus_haut(S, j, K):
    if j - K < 0:
        return NAN
    m = S.h[j - K]
    for i in range(j - K + 1, j):
        m = S.h[i] if S.h[i] > m else m
    return m


@portable
def plus_bas(S, j, K):
    if j - K < 0:
        return NAN
    m = S.l[j - K]
    for i in range(j - K + 1, j):
        m = S.l[i] if S.l[i] < m else m
    return m


@portable
def place(S, j, K):
    """Place du prix dans la fourchette des K dernieres bougies : 0 en bas, 1 en haut ; 0,5 si elle est nulle."""
    a, b = plus_haut(S, j, K), plus_bas(S, j, K)
    if a != a:
        return NAN
    return propre((S.o[j] - b) / (a - b)) if a > b else 0.5


@portable
def largeur(S, j, u, K):
    """log(plus haut / plus bas) / (u x racine(K))."""
    a, b = plus_haut(S, j, K), plus_bas(S, j, K)
    if a != a or not u > 0.0:
        return NAN
    return propre(ecart_log(a, b) / (u * np.sqrt(float(K))))


@portable
def etendue_moyenne(S, j, u, K):
    """Moyenne de (haut - bas) sur K bougies, rapportee a u x prix."""
    if j - K < 0 or not (u > 0.0 and S.o[j] > 0.0):
        return NAN
    s = 0.0
    for i in range(j - K, j):
        s += S.h[i] - S.l[i]
    return propre(s / float(K) / (u * S.o[j]))


@portable
def compression(S, j, K1, K2):
    """Fourchette des K1 dernieres bougies / fourchette des K2 dernieres ; 1 si la grande est nulle."""
    a, b, c, d = plus_haut(S, j, K1), plus_bas(S, j, K1), plus_haut(S, j, K2), plus_bas(S, j, K2)
    if a != a or c != c:
        return NAN
    return propre((a - b) / (c - d)) if c > d else 1.0


@portable
def expo_prix(S, j, w):
    """Moyenne exponentielle des clotures, repartie de zero sur TOURS x w bougies."""
    n = TOURS * w
    if j - n < 0:
        return NAN
    k = 2.0 / (float(w) + 1.0)
    e = S.c[j - n]
    for i in range(j - n + 1, j):
        e += k * (S.c[i] - e)
    return propre(e)


@portable
def pente(S, j, u, K):
    """Pente par bougie de la droite ajustee aux K dernieres clotures, rapportee a u x prix."""
    if j - K < 0 or not (u > 0.0 and S.o[j] > 0.0):
        return NAN
    x = float(K)
    m = (x - 1.0) / 2.0
    c0 = S.c[j - K]
    s = 0.0
    for q in range(K):
        s += (float(q) - m) * (S.c[j - K + q] - c0)
    return propre(s / (x * (x * x - 1.0) / 12.0) / (u * S.o[j]))


@portable
def rang(S, j, col, K):
    """Rang de la derniere valeur parmi les K precedentes : part de valeurs plus petites, les egales comptant pour moitie."""
    if j - 1 - K < 0:
        return NAN
    v = valeur(S, j - 1, col)
    s = 0.0
    for i in range(j - 1 - K, j - 1):
        x = valeur(S, i, col)
        if x < v:
            s += 1.0
        elif x == v:
            s += 0.5
    return s / float(K)


# -------------------------------------------------------------------------------------------------------- volatilite
@portable
def vol_realisee(S, j, K):
    """Racine de la moyenne des carres des variations d'une bougie a la suivante, sur K variations."""
    if j - K - 1 < 0:
        return NAN
    return vol_jusqu_a(S, j, K, S.r[j - 1])


@portable
def vol_jusqu_a(S, j, K, derniere):
    """vol_realisee dont la derniere variation est donnee : celle du second indice peut etre provisoire."""
    if j - K - 1 < 0:
        return NAN
    s, n = 0.0, 0
    for i in range(j - K, j):
        r = S.r[i] if i < j - 1 else derniere
        if S.t[i] - S.t[i - 1] <= TROU_MAX_S and r == r:
            s += r * r
            n += 1
    if n * 2 < K:
        return NAN
    return propre(np.sqrt(s / float(n)))


@portable
def vol_expo(S, j, w):
    """Comme vol_realisee, en moyenne exponentielle repartie de zero sur TOURS x w variations ; carres plafonnes."""
    m = TOURS * w
    if j - m - 1 < 0:
        return NAN
    k = 2.0 / (float(w) + 1.0)
    e, n = 0.0, 0
    for i in range(j - m, j):
        if S.t[i] - S.t[i - 1] <= TROU_MAX_S and S.r[i] == S.r[i]:
            x = S.r[i] * S.r[i]
            if n == 0:
                e = x
            else:
                if e > 0.0 and x > PLAFOND * e:
                    x = PLAFOND * e
                e += k * (x - e)
            n += 1
    if n * 2 < m:
        return NAN
    return propre(np.sqrt(e))


@portable
def rapport_log(S, j, a, b):
    return propre(ecart_log(a, b))


# ------------------------------------------------------------------------------------- ancres : journee, seance principale
@portable
def ouverture_bloc(S, j, genre):
    a = debut_bloc(S, j, genre)
    return S.o[a] if a >= 0 else NAN


@portable
def haut_bloc(S, j, genre):
    """Plus haut des bougies finies depuis l'ouverture du bloc ; a la premiere bougie, le prix d'ouverture."""
    a = debut_bloc(S, j, genre)
    if a < 0:
        return NAN
    m = S.o[a]
    for i in range(a, j):
        m = S.h[i] if S.h[i] > m else m
    return m


@portable
def bas_bloc(S, j, genre):
    a = debut_bloc(S, j, genre)
    if a < 0:
        return NAN
    m = S.o[a]
    for i in range(a, j):
        m = S.l[i] if S.l[i] < m else m
    return m


@portable
def moyenne_bloc(S, j, genre, ponderee):
    """Moyenne des clotures depuis l'ouverture du bloc ; ponderee = 1 : par le nombre de ticks (faute de volume)."""
    a = debut_bloc(S, j, genre)
    if a < 0:
        return NAN
    s, p = 0.0, 0.0
    for i in range(a, j):
        x = float(S.n[i]) if ponderee == 1 else 1.0
        s += x * S.c[i]
        p += x
    return propre(s / p) if p > 0.0 else S.o[j]


@portable
def unite_bloc(S, j, u, genre):
    """u x racine(nombre de bougies finies depuis l'ouverture du bloc, au moins 1)."""
    a = debut_bloc(S, j, genre)
    if a < 0:
        return NAN
    return propre(u * np.sqrt(float(j - a if j > a else 1)))


@portable
def distance(S, j, niveau, u):
    """log(prix / niveau) / u."""
    if not u > 0.0:
        return NAN
    return propre(ecart_log(S.o[j], niveau) / u)


# ------------------------------------------------------------------------------------------------------ niveaux passes
@portable
def bornes_passees(S, j, bloc):
    """[a, b) : 1 la veille ; 2 la derniere seance principale finie ; 3 la nuit (bougies hors seance principale depuis la fin de cette
    seance, jusqu'a l'ouverture de la seance en cours, ou jusqu'a maintenant). (-1, -1) : inconnu."""
    if bloc == 1:
        b = debut_bloc(S, j, 0)
        if b < 0:
            return -1, -1
        a = premier(S.jour, 0, b, S.jour[b - 1])
        return (a, b) if a > 0 else (-1, -1)
    e = j
    if S.ph[j] == 1:
        e = debut_bloc(S, j, 1)
    fin = e
    for _ in range(RECUL + 1):
        if fin <= 0:
            return -1, -1
        a = premier(S.jour, 0, fin, S.jour[fin - 1])
        if a == 0:
            return -1, -1
        x = premier(S.ph, a, fin, 1)
        y = premier(S.ph, a, fin, 2)
        if y > x:
            return (x, y) if bloc == 2 else (y, e)
        fin = a
    return -1, -1


@portable
def niveau_passe(S, j, bloc, quoi):
    """quoi : 0 plus haut, 1 plus bas, 2 derniere cloture, 3 premiere ouverture."""
    a, b = bornes_passees(S, j, bloc)
    if a < 0 or b <= a:
        return NAN
    if quoi == 2:
        return S.c[b - 1]
    if quoi == 3:
        return S.o[a]
    m = S.h[a] if quoi == 0 else S.l[a]
    for i in range(a + 1, b):
        if quoi == 0:
            m = S.h[i] if S.h[i] > m else m
        else:
            m = S.l[i] if S.l[i] < m else m
    return m


@portable
def ecart_ouverture(S, j, u, genre):
    """Gap : log(ouverture de la journee / cloture de la veille) / u, ou la meme chose entre deux seances principales."""
    a = debut_bloc(S, j, genre)
    if a < 0 or not u > 0.0:
        return NAN
    avant = S.c[a - 1] if genre == 0 else niveau_passe(S, j, 2, 2)
    return propre(ecart_log(S.o[a], avant) / u)


# ------------------------------------------------------------------------- comparaison aux journees precedentes
@portable
def horloge(S, i, genre):
    return S.mj[i] if genre == 0 else S.ms[i]


@portable
def derniere_a_l_heure(S, a, b, genre, minute):
    """Derniere bougie de [a, b) commencee au plus tard a cette minute du bloc, vieille d'au plus AGE_MAX minutes ; sinon -1."""
    p = (premier(S.mj, a, b, minute + 1) if genre == 0 else premier(S.ms, a, b, minute + 1)) - 1
    if p < a or minute - horloge(S, p, genre) > AGE_MAX:
        return -1
    return p


@portable
def bruit(S, j, genre, N, minimum):
    """Zone de bruit : mouvement depuis l'ouverture du bloc / mouvement absolu moyen a la meme minute sur les N journees precedentes
    (au moins `minimum` journees utilisables)."""
    a = debut_bloc(S, j, genre)
    if a < 0 or a == j:
        return NAN
    minute = horloge(S, j, genre) - 1
    s, n = 0.0, 0
    b = debut_bloc(S, j, 0)
    for _ in range(N):
        d = premier(S.jour, 0, b, S.jour[b - 1])
        if d == 0:
            return NAN
        x = d if genre == 0 else premier(S.ph, d, b, 1)
        if x < b and (genre == 0 or S.ph[x] == 1):
            p = derniere_a_l_heure(S, x, b, genre, minute)
            if p >= 0:
                v = ecart_log(S.c[p], S.o[x])
                if v == v:
                    s += v if v >= 0.0 else -v
                    n += 1
        b = d
    if n < minimum or not s > 0.0:
        return NAN
    return propre(ecart_log(S.o[j], S.o[a]) / (s / float(n)))


@portable
def moyenne_colonne(S, p, col, K):
    """Moyenne d'une colonne sur les K bougies qui finissent a p compris."""
    s = 0.0
    for i in range(p - K + 1, p + 1):
        s += valeur(S, i, col)
    return s / float(K)


@portable
def rapport_habitude(S, j, col, K, N, minimum):
    """Moyenne d'une colonne sur les K dernieres bougies / sa moyenne a la meme minute de la journee sur les N journees precedentes."""
    b = debut_bloc(S, j, 0)
    if b < 0 or j - K < 0:
        return NAN
    minute = S.mj[j] - 1
    s, n = 0.0, 0
    for _ in range(N):
        d = premier(S.jour, 0, b, S.jour[b - 1])
        if d == 0:
            return NAN
        p = derniere_a_l_heure(S, d, b, 0, minute)
        if p >= 0:
            if p - K + 1 < 0:
                return NAN
            s += moyenne_colonne(S, p, col, K)
            n += 1
        b = d
    if n < minimum or not s > 0.0:
        return NAN
    return propre(moyenne_colonne(S, j - 1, col, K) / (s / float(n)))


# ------------------------------------------------------------------------------------------------- forme et mouvement
@portable
def forme(S, j, K, quoi):
    """Les K dernieres bougies vues comme une seule : 0 corps signe, 1 meche haute, 2 meche basse, en part de l'etendue (0 si nulle)."""
    a, b = plus_haut(S, j, K), plus_bas(S, j, K)
    if a != a:
        return NAN
    if not a > b:
        return 0.0
    o, c = S.o[j - K], S.c[j - 1]
    if quoi == 0:
        return propre((c - o) / (a - b))
    if quoi == 1:
        return propre((a - (o if o > c else c)) / (a - b))
    return propre(((o if o < c else c) - b) / (a - b))


@portable
def suite(S, j, K):
    """Nombre de bougies de meme sens a la suite, avec leur signe, au plus K."""
    if j - K < 0:
        return NAN
    sens = 0
    for q in range(1, K + 1):
        d = 1 if S.c[j - q] > S.o[j - q] else (-1 if S.c[j - q] < S.o[j - q] else 0)
        if q == 1:
            sens = d
        if d != sens or d == 0:
            return float(sens * (q - 1))
    return float(sens * K)


@portable
def part_hausses(S, j, K):
    if j - K < 0:
        return NAN
    s = 0
    for i in range(j - K, j):
        if S.c[i] > S.o[i]:
            s += 1
    return float(s) / float(K)


@portable
def efficacite(S, j, K):
    """Mouvement net / chemin parcouru sur K variations ; 0 si le prix n'a pas bouge."""
    if j - 1 - K < 0:
        return NAN
    s = 0.0
    for i in range(j - K, j):
        s += S.r[i] if S.r[i] >= 0.0 else -S.r[i]
    if s != s:
        return NAN
    v = ecart_log(S.c[j - 1], S.c[j - 1 - K])
    return propre((v if v >= 0.0 else -v) / s) if s > 0.0 else 0.0


@portable
def fausse_cassure(S, j, u, K1, K2, cote):
    """Les K1 dernieres bougies ont depasse l'extreme des K2 bougies d'avant (cote 0 : plus haut, 1 : plus bas) et le prix est revenu
    de l'autre cote : taille du depassement, log / u. 0 sinon."""
    if j - K1 - K2 < 0 or not u > 0.0:
        return NAN
    if cote == 0:
        a, b = plus_haut(S, j, K1), plus_haut(S, j - K1, K2)
        return propre(ecart_log(a, b) / u) if a > b and S.o[j] < b else 0.0
    a, b = plus_bas(S, j, K1), plus_bas(S, j - K1, K2)
    return propre(ecart_log(b, a) / u) if a < b and S.o[j] > b else 0.0


# ------------------------------------------------------------------------------------------------------ ticks et cout
@portable
def desequilibre(S, j, K):
    """(hausses - baisses) / (hausses + baisses) du prix milieu, tick par tick, sur K bougies ; 0 sans mouvement."""
    if j - K < 0:
        return NAN
    a, b = 0, 0
    for i in range(j - K, j):
        a += S.hau[i]
        b += S.bai[i]
    return float(a - b) / float(a + b) if a + b > 0 else 0.0


@portable
def cout(S, j, u, K):
    """Spread moyen des K dernieres bougies / (u x prix)."""
    if j - K < 0 or not (u > 0.0 and S.o[j] > 0.0):
        return NAN
    return propre(moyenne_colonne(S, j - 1, 3, K) / (u * S.o[j]))


# ------------------------------------------------------------------------------------------------- saison (petits entiers)
@portable
def minute_jour(S, j):
    return float(S.mj[j])


@portable
def minute_heure(S, j):
    return float(S.t[j] // 60 % 60)


@portable
def jour_de_semaine(S, j):
    return float(heures.jour_semaine(S.jour[j]))


@portable
def phase(S, j):
    """0 avant la seance principale, 1 pendant, 2 apres ; manquante si le laboratoire ne connait pas la seance de l'indice."""
    return float(S.ph[j]) if S.ph[j] >= 0 else NAN


@portable
def minute_de_seance(S, j):
    return float(S.ms[j]) if S.ph[j] == 1 else NAN


@portable
def fenetre_courtier(S, j, quoi):
    """Minutes depuis l'ouverture (0) ou avant la fermeture (1) de la fenetre du courtier ; manquant si ferme ou calendrier depasse."""
    e, d, f = heures.fenetre(S.ind, S.t[j])
    if e != 1:
        return NAN
    return float((S.t[j] - d) // 60) if quoi == 0 else float((f - S.t[j]) // 60)


@portable
def trou(S, j):
    """Minutes sans tick juste avant la bougie j, au plus 1000."""
    if j < 1:
        return NAN
    m = (S.t[j] - S.t[j - 1]) // 60 - 1
    return float(m if m < 1000 else 1000)


@portable
def temps_perdu(S, j, K):
    """Minutes sans bougie pendant les K dernieres bougies, au plus 10000 : dit au modele si une fenetre enjambe un trou."""
    if j - K < 0:
        return NAN
    m = (S.t[j] - S.t[j - K]) // 60 - K
    return float(m if m < 10000 else 10000)


# --------------------------------------------------------------------------------------------------------- autre indice
@portable
def derniere_connue(T, n, limite):
    """Derniere bougie de T[0:n] commencee au plus tard a `limite` (s), vieille d'au plus AGE_MAX minutes ; sinon -1."""
    p = premier(T.t, 0, n, limite + 1) - 1
    if p < 0 or limite - T.t[p] > AGE_MAX * 60:
        return -1
    return p


@portable
def vue(T, limite):
    """Derniere bougie du second indice telle qu'on la connait a l'instant de decision (`limite` : debut de la derniere minute finie) : (son rang,
    sa cloture). Si son dernier tick est encore suspect, c'est la cloture sans lui ; si la bougie n'existe pas sans lui, la bougie d'avant."""
    p = premier(T.t, 0, T.t.shape[0], limite + 1) - 1
    if p < 0:
        return -1, NAN
    if T.tj[p] <= limite:
        return p, T.c[p]
    if T.cp[p] == T.cp[p]:
        return p, T.cp[p]
    return p - 1, (T.c[p - 1] if p > 0 else NAN)


@portable
def variation_horloge(T, p, prix, limite, k, K):
    """Variation sur k minutes d'horloge jusqu'a la bougie p (cloture `prix`), connue a `limite` et vieille d'au plus AGE_MAX minutes, en
    ecarts-types (volatilite realisee sur K x racine(k))."""
    if p < 0 or limite - T.t[p] > AGE_MAX * 60:
        return NAN
    q = derniere_connue(T, p + 1, limite - k * 60)
    if q < 0:
        return NAN
    v = vol_jusqu_a(T, p + 1, K, ecart_log(prix, T.c[p - 1]) if p > 0 else NAN)
    if not v > 0.0:
        return NAN
    return propre(ecart_log(prix, T.c[q] if q < p else prix) / (v * np.sqrt(float(k))))


@portable
def autre_variation(S, j, T, k, K):
    """Second indice, REGLE D'ALIGNEMENT : a l'ouverture de la bougie j (minute t[j]), la derniere bougie connue du second indice est la
    derniere commencee avant t[j], c'est-a-dire a t[j] - 60 au plus tard, vieille d'au plus AGE_MAX minutes, et telle qu'on la connait avant
    t[j] (`vue`)."""
    limite = S.t[j] - 60
    p, prix = vue(T, limite)
    return variation_horloge(T, p, prix, limite, k, K)


@portable
def avance_autre(S, j, T, k, K):
    """Variation du second indice moins celle du premier, memes instants, memes unites : positif si le second a de l'avance."""
    limite = S.t[j] - 60
    p, prix = vue(T, limite)
    x = variation_horloge(T, p, prix, limite, k, K)
    return propre(x - variation_horloge(S, j - 1, S.c[j - 1] if j > 0 else NAN, limite, k, K))


# --------------------------------------------------------------------------------------------------------- declarations
# nom : (nombre d'unites en tete des arguments, lit le second indice, historique(arguments) -> (journees precedentes, bougies avant elles))
# « journees = d » : le tableau doit contenir en entier la journee en cours et les d journees precedentes, plus `bougies` bougies avant
# (au moins une, pour savoir que la journee est entiere). « journees = -1 » : seules comptent les `bougies` avant j.
def _k(*positions, plus=0, fois=1):
    return lambda *a: (-1, max(a[p] for p in positions) * fois + plus)


def _j(n):
    return lambda *a: (n, 1)


PRIMITIVES = {
    "moyenne": (0, False, _k(0)), "ecart_type": (0, False, _k(0)), "score_z": (0, False, _k(0)),
    "variation": (1, False, _k(0, plus=1)), "plus_haut": (0, False, _k(0)), "plus_bas": (0, False, _k(0)),
    "place": (0, False, _k(0)), "largeur": (1, False, _k(0)), "etendue_moyenne": (1, False, _k(0)),
    "compression": (0, False, _k(0, 1)), "expo_prix": (0, False, _k(0, fois=TOURS)), "pente": (1, False, _k(0)),
    "rang": (0, False, _k(1, plus=1)), "vol_realisee": (0, False, _k(0, plus=1)), "vol_expo": (0, False, _k(0, fois=TOURS, plus=1)),
    "rapport_log": (2, False, lambda *a: (-1, 0)),
    "ouverture_bloc": (0, False, _j(0)), "haut_bloc": (0, False, _j(0)), "bas_bloc": (0, False, _j(0)),
    "moyenne_bloc": (0, False, _j(0)), "unite_bloc": (1, False, _j(0)), "distance": (2, False, lambda *a: (-1, 0)),
    "niveau_passe": (0, False, lambda bloc, quoi: (1 if bloc == 1 else RECUL + 1, 1)),
    "ecart_ouverture": (1, False, lambda genre: (0 if genre == 0 else RECUL + 1, 1)),
    "bruit": (0, False, lambda genre, N, minimum: (N, 1)),
    "rapport_habitude": (0, False, lambda col, K, N, minimum: (N, K)),
    "forme": (0, False, _k(0)), "suite": (0, False, _k(0)), "part_hausses": (0, False, _k(0)), "efficacite": (0, False, _k(0, plus=1)),
    "fausse_cassure": (1, False, lambda K1, K2, cote: (-1, K1 + K2)),
    "desequilibre": (0, False, _k(0)), "cout": (1, False, _k(0)),
    "minute_jour": (0, False, lambda: (-1, 0)), "minute_heure": (0, False, lambda: (-1, 0)), "jour_de_semaine": (0, False, lambda: (-1, 0)),
    "phase": (0, False, lambda: (-1, 0)), "minute_de_seance": (0, False, lambda: (-1, 0)), "fenetre_courtier": (0, False, lambda quoi: (-1, 0)),
    "trou": (0, False, lambda: (-1, 1)), "temps_perdu": (0, False, _k(0)),
    # second indice : les memes nombres de bougies, comptes avant l'instant de decision dans chaque serie ; deux de plus que la fenetre : la
    # premiere variation, et la derniere bougie du second indice quand elle n'existe pas encore sans son tick suspect
    "autre_variation": (0, True, lambda k, K: (-1, max(K, k + AGE_MAX) + 2)),
    "avance_autre": (0, True, lambda k, K: (-1, max(K, k + AGE_MAX) + 2)),
}

# ce que chaque argument a le droit d'etre : un entier au moins egal a ce nombre, ou un code pris dans cette liste
_F, _G, _COL = 1, (0, 1), (0, 1, 2, 3)               # fenetre ; genre de bloc, cote ou « oui/non » ; colonne de `valeur`
ARGUMENTS = {
    "moyenne": (_F,), "ecart_type": (_F,), "score_z": (_F,), "variation": (0,), "plus_haut": (_F,), "plus_bas": (_F,), "place": (_F,),
    "largeur": (_F,), "etendue_moyenne": (_F,), "compression": (_F, _F), "expo_prix": (_F,), "pente": (2,), "rang": (_COL, _F),
    "vol_realisee": (_F,), "vol_expo": (_F,), "rapport_log": (), "ouverture_bloc": (_G,), "haut_bloc": (_G,), "bas_bloc": (_G,),
    "moyenne_bloc": (_G, _G), "unite_bloc": (_G,), "distance": (), "niveau_passe": ((1, 2, 3), (0, 1, 2, 3)), "ecart_ouverture": (_G,),
    "bruit": (_G, _F, _F), "rapport_habitude": (_COL, _F, _F, _F), "forme": (_F, (0, 1, 2)), "suite": (_F,), "part_hausses": (_F,),
    "efficacite": (_F,), "fausse_cassure": (_F, _F, _G), "desequilibre": (_F,), "cout": (_F,), "minute_jour": (), "minute_heure": (),
    "jour_de_semaine": (), "phase": (), "minute_de_seance": (), "fenetre_courtier": (_G,), "trou": (), "temps_perdu": (_F,),
    "autre_variation": (_F, _F), "avance_autre": (_F, _F),
}
