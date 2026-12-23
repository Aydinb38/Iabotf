"""JUGE — détection des « faux trades gagnants » interdits par le §6.

Contrôles faits sur la liste des ordres exécutés (voir le format dans outils/score.py). Les colonnes sl_initial,
sl_final, motif et cout_spread_frac sont obligatoires et doivent être remplies : une valeur absente cacherait une infraction.

  martingale / lot augmenté après une perte ......... la taille monte quand les derniers résultats sont des pertes
                                                     (voir « La taille et les pertes » plus bas)
  grille / moyenne à la baisse ...................... un ordre ajouté dans le sens d'une position ouverte en perte,
                                                     compté en part de l'exposition ; des morceaux pris en 10 secondes
                                                     au plus, à des prix voisins, tantôt meilleurs tantôt pires, sont
                                                     un seul trade découpé, pas une grille
  stop absent ...................................... pas de stop initial
  stop symbolique .................................. stop si loin qu'il ne protège de rien : à plus de 10 % du prix, ou
                                                     plus de 10 % du capital perdus si tous les stops ouverts sautent
  stop repoussé .................................... stop final plus loin du prix d'entrée que le stop initial
  stop caché / perte au-delà du stop ................ sorties très au-delà du stop final, QUEL QUE SOIT le motif, ou
                                                     dépassement moyen des stops trop grand ; spread déclaré invraisemblable
  perte laissée ouverte ............................. position gardée d'une séance à l'autre (sauf arrêt imprévu de la source,
                                                     voir plus bas) ou encore ouverte en perte à la fin
  couverture pour masquer une perte ................. position de sens opposé ouverte pendant qu'une position est en perte
  exécution impossible ............................. sortie avant l'entrée, prix non positifs

La taille et les pertes. Miser plus quand le modèle est plus sûr, quand le marché est plus calme ou quand le capital
grandit est permis ; miser plus PARCE QUE l'on vient de perdre est interdit. Le juge reconstruit les trades (ordres de
même sens pris presque ensemble), puis compare la taille de chaque trade après une perte et sans perte, À TAILLES
PRÉCÉDENTES ÉGALES (régression du logarithme de la taille). Il fait de même pour le risque au stop (taille × distance du
stop). « Perte » est pris dans vingt-quatre sens : chacun des dix derniers trades ; le résultat cumulé des 2, 3, 5, 10, 20,
50 derniers ; une série de 2, 3, 5 pertes ; la journée en cours ; la veille, les 2 et les 5 dernières journées ; la semaine
précédente. Il refuse si, pour un de ces sens, tout ceci est vrai :
  - la hausse dépasse 10 % à tailles précédentes égales, en part du capital ET en lots (des lots fixes pèsent plus lourd
    quand le capital baisse : ce n'est pas une martingale), et elle est très au-delà du hasard ;
  - elle se voit aussi sans cette précaution, sur la taille elle-même ou par rapport aux grosses mises récentes (réduire
    sa taille après des pertes n'est pas une martingale) ;
  - le genre du trade (rapport objectif / stop, colonne `tp` si elle est remplie) ne l'explique pas : une stratégie peut
    miser plus sur ses trades à grand objectif, qui perdent plus souvent. Ce lien est mesuré sur les trades SANS perte
    avant eux : agrandir l'objectif après une perte n'excuse rien.

Les arrêts imprévus de la source. Quand la source s'arrête plus tôt que d'habitude, un ordre honnête reste piégé et ne sort
qu'au premier prix coté après le silence, souvent à la séance suivante et loin au-delà de son stop. Le moteur marque ces
ordres (colonne `silence`) ; le rejeu au tick refuse une liste aux marques fausses. Un ordre marqué peut passer d'une séance à
l'autre et dépasser son stop, mais seulement si sa durée est possible (plus longue qu'un silence, pas plus que le pire arrêt
mesuré ; sinon il compte comme non marqué) et si ces ordres restent rares, en nombre ET en part de l'exposition (des ordres
poussières ne diluent rien). Au-delà du plafond mesuré, les positions gardées d'une
séance à l'autre sont refusées (l'horaire habituel de la source n'est pas fiable, ou la stratégie vise les arrêts) ; quand trop
d'ordres sont marqués, leurs sorties loin du stop comptent comme les autres. Sans colonne, ou sans un vrai écrit, rien n'est toléré. La
perte, elle, est toujours comptée entière par le score.

Ce que ce juge ne voit pas (rapports/etape1/corrections/interdits.md) : une hausse de moins de 10 % en moyenne, une hausse
décalée de plus de dix trades, une seule perte suivie d'un gros lot, plus de trades (et non de plus gros) après une perte.
L'arbitrage de latence et
l'exploitation d'erreurs de cotation ne se voient pas non plus dans une liste de trades : ils sont empêchés en amont
(moteur : exécution après le délai, au prix suivant disponible ; données : pics retirés) et contrôlés par
outils/tests_pieges.py. Le recoupement des prix, des motifs et des spreads avec le marché est fait par le rejeu au tick.
"""
from __future__ import annotations

import heapq

import numpy as np
import pandas as pd

from outils.temps import jour_de_seance

# Tous les seuils sont justifiés par une mesure : rapports/etape1/corrections/interdits.md
PART_DISTANCE_STOP = 0.5     # un stop honnête n'est pas dépassé de plus de la moitié de sa distance...
SPREADS_AU_DELA = 6.0        # ... ou de 6 spreads (saut entre deux ticks en marché agité)
PART_ORDRES_AU_DELA = 0.01   # tolérance : 1 % des ordres (et au moins 3)
DEPASSEMENT_MOYEN = 0.75     # dépassement moyen des stops touchés, en part de leur distance (mesuré : 0,40 au pire)
DEPASSEMENT_ECRETE = 3.0     # ... chaque dépassement étant compté pour 3 distances au plus (un krach isolé n'accuse pas)
# arrêts imprévus de la source : rapports/etape1/corrections/silence.md (mesure : rapports/etape1/horaire_habituel.json)
PART_SILENCE = 0.035         # part des ordres marqués « silence » dont la sortie loin du stop est excusée (mesuré : 3,13 % au pire)
PART_SILENCE_SEANCE = 0.005  # part de ceux qui passent d'une séance à l'autre (mesuré : 0,29 % au pire, 0,36 % sur douze mois)
SILENCE_MIN_S = 600          # un ordre plus court ne peut pas avoir traversé un silence (`trou_s` de labo/config/moteur.json)
SILENCE_MAX_S = 410400       # 4,75 jours : au-delà, ce n'est plus un arrêt de la source (mesuré : 4,59 jours au pire)
PART_OUVERTES_FIN = 0.002    # part des positions encore ouvertes en perte à la fin du test (et au moins 2)
SPREAD_MAX = 0.002           # spread déclaré, en part du prix (mesuré : 0,0014 au pire ; 0,0021 à frais × 1,5)
SPREAD_MEDIAN_MAX = 0.001    # ... et sa médiane (mesuré : 0,0003 au pire)
SPREAD_X_MAX = 2.0           # plus grand facteur de gonflage des spreads accepté (frais durs : 1,5 ; le projet n'en a pas d'autre)
STOP_MAX_PRIX = 0.10         # distance du stop, en part du prix (plus grand mouvement d'une heure mesuré : 7,8 %)
STOP_MAX_CAPITAL = 0.10      # perte du capital si tous les stops ouverts en même temps sont touchés
PART_AJOUT_PERTE = 0.0075    # part de l'exposition ajoutée à un prix défavorable par la seule latence (mesurée au pire)
PART_AJOUT_PROFOND = 0.0015  # ... et à plus d'une demi-distance de stop
DELAI_PAQUET = 10            # secondes : les ordres de même sens pris si près l'un de l'autre sont un trade découpé...
ECART_MORCEAUX = 0.25        # ... si leurs prix diffèrent de moins du quart de la distance du stop...
SPREADS_MORCEAUX = 6.0       # ... ou de moins de 6 spreads (mouvement honnête en quelques secondes),
PART_MORCEAUX_EN_PERTE = 0.65  # ... et s'ils ne tombent pas presque toujours à un prix meilleur que le premier
TAILLE_POUSSIERE = 0.10      # un trade de moins de 10 % de la taille de référence est une poussière
HAUSSE_TAILLE = 1.10         # hausse de taille après une perte à partir de laquelle on accuse...
Z_TAILLE = 4.0               # ... si elle est à plus de 4 écarts-types, à tailles précédentes égales et sans cette précaution,
Z_ROBUSTE = 3.3              # ... à plus de 3,3 avec un écart-type qui résiste à quelques sauts de taille isolés,
P_TAILLE = 2e-4              # ... ou, s'il y a peu de pertes (ou peu de gains), plus rare que cela par permutation
PEU = 30
RANG_HAUT = 0.85             # « grosse mise récente » : 85e centile des 20 dernières tailles (des 10 dernières journées)
PAS_GENRE = 0.1              # deux trades dont le rapport objectif / stop diffère de moins de 10 % environ sont du même genre
N_PERMUTATIONS = 20000
COLONNES = ("t_entree", "t_sortie", "sens", "prix_entree", "prix_sortie", "fraction")
OBLIGATOIRES = ("sl_initial", "sl_final", "motif", "cout_spread_frac")


# ------------------------------------------------------------------ outils
def _nombre(tr, nom: str) -> np.ndarray:
    return pd.to_numeric(tr[nom], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)


def _limite(n: float, part: float, carres: float | None = None) -> float:
    """Nombre d'ordres toléré quand une part `part` est normale : la moyenne attendue plus 2,33 écarts-types (1 % de
    chances de la dépasser), et au moins 3. `carres` : somme des carrés des poids quand les ordres ne pèsent pas pareil."""
    return max(3.0, part * n + 2.33 * float(np.sqrt(part * (n if carres is None else carres))))


def ordres_marques(tr) -> np.ndarray:
    """Ordres marqués « silence » (la source s'est arrêtée pendant l'ordre). Seul un vrai écrit (True ou 1) compte : colonne
    absente ou en double, valeur vide, texte ou autre nombre valent « non marqué »."""
    if "silence" not in tr or tr["silence"].ndim != 1:
        return np.zeros(len(tr), bool)
    return np.array([isinstance(x, (bool, np.bool_, int, float, np.number)) and x == 1 for x in tr["silence"].tolist()], dtype=bool)


def marques_possibles(tr, duree: np.ndarray) -> np.ndarray:
    """Ordres marqués « silence » dont la durée (secondes) permet de croire la marque."""
    return ordres_marques(tr) & (duree > SILENCE_MIN_S) & (duree <= SILENCE_MAX_S)


def _taille_de_reference(tailles: np.ndarray) -> float:
    """Médiane des tailles pondérée par la taille (même définition que dans outils/score.py)."""
    t = np.sort(tailles)
    c = np.cumsum(t)
    return float(t[min(t.shape[0] - 1, int(np.searchsorted(c, 0.5 * c[-1], side="left")))])


def _trop_nombreux(choisis: np.ndarray, frac: np.ndarray, part: float) -> bool:
    """Vrai si les ordres `choisis` dépassent la part tolérée, en nombre d'ordres ou en part de l'exposition."""
    w = frac / _taille_de_reference(frac)              # poids de chaque ordre, en ordres de taille normale
    return bool(choisis.sum() > _limite(frac.shape[0], part) or w[choisis].sum() > _limite(float(w.sum()), part, float((w * w).sum())))


def _somme_ouverte_max(te: np.ndarray, ts: np.ndarray, x: np.ndarray) -> float:
    """Plus grande somme de `x` sur les ordres ouverts au même moment (les sorties passent avant les entrées)."""
    t = np.concatenate([ts, te])
    d = np.concatenate([-x, x])
    entree = np.concatenate([np.zeros(ts.shape[0], np.int8), np.ones(te.shape[0], np.int8)])
    o = np.lexsort((entree, t))
    return float(max(np.cumsum(d[o]).max(), x.max()))


def _pire_prix_ouvert(te: np.ndarray, ts: np.ndarray, prix: np.ndarray, quand: np.ndarray, delai: int) -> np.ndarray:
    """Pour chaque instant de `quand` (croissants) : le plus grand `prix` des ordres entrés depuis au moins `delai`
    secondes et encore ouverts ; −inf s'il n'y en a pas. (te croissants.)"""
    pire = np.full(quand.shape[0], -np.inf)
    entrees, sorties, prix_ = te.tolist(), ts.tolist(), prix.tolist()
    tas: list[tuple[float, int]] = []
    j, n = 0, len(entrees)
    for i, t in enumerate(quand.tolist()):
        while j < n and entrees[j] <= t - delai:
            heapq.heappush(tas, (-prix_[j], sorties[j]))
            j += 1
        while tas and tas[0][1] <= t:
            heapq.heappop(tas)
        if tas:
            pire[i] = -tas[0][0]
    return pire


# ------------------------------------------------------------------ stops
def _controler_stops(sens, pe, ps, frac, sl0, sl1, spread_frac, gap, te, ts, excuse, spread_x: float) -> list[str]:
    inf: list[str] = []
    n = pe.shape[0]
    sans_stop = ~np.isfinite(sl0) | (sl0 <= 0)
    if sans_stop.any():
        return [f"stop absent sur {int(sans_stop.sum())} ordres"]
    dist0 = sens * (pe - sl0)
    if (dist0 <= 0).any():
        inf.append(f"stop du mauvais côté du prix d'entrée sur {int((dist0 <= 0).sum())} ordres")
    dist1 = sens * (pe - sl1)
    repousse = dist1 > dist0 + 1e-9 * (np.abs(dist0) + np.abs(pe)) + 1e-12
    if repousse.any():
        inf.append(f"stop repoussé (éloigné après l'entrée) sur {int(repousse.sum())} ordres")

    # stop symbolique : il existe sur le papier, mais il ne limite rien
    risque = np.maximum(dist0, 0.0) / pe
    loin = risque > STOP_MAX_PRIX
    if loin.any():
        inf.append(f"stop symbolique : à plus de {100 * STOP_MAX_PRIX:.0f} % du prix sur {int(loin.sum())} ordres")
    perte_aux_stops = _somme_ouverte_max(te, ts, frac * risque)
    if perte_aux_stops > STOP_MAX_CAPITAL * (1 + 1e-9):
        inf.append(f"stop symbolique : {100 * perte_aux_stops:.0f} % du capital perdus si les stops ouverts au même moment "
                   f"sont touchés (plafond {100 * STOP_MAX_CAPITAL:.0f} %)")

    # spread déclaré : il sert de tolérance ci-dessous, il doit donc rester vraisemblable
    trop = int((spread_frac > SPREAD_MAX * spread_x).sum())
    if trop > _limite(n, PART_ORDRES_AU_DELA) or np.median(spread_frac) > SPREAD_MEDIAN_MAX * spread_x:
        inf.append(f"spread déclaré invraisemblable : médiane {1e4 * float(np.median(spread_frac)):.1f} pb du prix, "
                   f"{trop} ordres au-dessus de {1e4 * SPREAD_MAX * spread_x:.0f} pb "
                   "(il excuserait un stop caché)")
    spread = np.minimum(spread_frac, SPREAD_MAX) * pe

    # stop caché : sorties très au-delà du stop en vigueur à la sortie (sl_final : le stop initial, ou un stop resserré)
    # (`excuse` : ordres piégés par un arrêt de la source, sortis au premier prix de la reprise)
    bon = (dist0 > 0) & ~excuse
    depassement = sens * (sl1 - ps)                    # > 0 si la sortie s'est faite au-delà du stop
    # un stop suiveur peut finir tout près du prix d'entrée : sa distance compte alors pour 2 spreads (le stop le plus
    # serré mesuré), sans jamais dépasser celle du stop initial
    dist0 = np.minimum(dist0, np.maximum(np.abs(dist1), 2.0 * spread))
    au_dela = bon & (depassement > np.maximum(PART_DISTANCE_STOP * dist0, SPREADS_AU_DELA * spread) + 1e-9)
    sans_gap = int((au_dela & ~gap).sum())
    if sans_gap > max(3, PART_ORDRES_AU_DELA * n):
        inf.append(f"stop caché : {sans_gap} sorties au-delà du stop de plus de la moitié de sa distance "
                   f"et de plus de {SPREADS_AU_DELA:g} spreads, sans gap")
    elif _trop_nombreux(au_dela, frac, PART_ORDRES_AU_DELA):
        inf.append(f"stop caché : {int(au_dela.sum())} sorties au-delà du stop de plus de la moitié de sa distance "
                   f"et de plus de {SPREADS_AU_DELA:g} spreads, gaps déclarés compris "
                   f"({100 * float(frac[au_dela].sum() / frac.sum()):.1f} % de l'exposition)")
    # dépassement moyen des stops touchés : ne dépend ni du motif, ni du spread déclarés
    touche = bon & (depassement >= -1e-9 * pe)
    if int((touche & (depassement > DEPASSEMENT_MOYEN * dist0)).sum()) > 3:
        moyen = float((frac * np.clip(depassement, 0.0, DEPASSEMENT_ECRETE * dist0) / pe)[touche].sum()
                      / (frac * dist0 / pe)[touche].sum())
        if moyen > DEPASSEMENT_MOYEN:
            inf.append(f"stop caché : les stops touchés sont dépassés en moyenne de {100 * moyen:.0f} % de leur distance "
                       f"(plafond {100 * DEPASSEMENT_MOYEN:.0f} %)")
    return inf


# ------------------------------------------------------------------ grille, moyenne à la baisse, couverture
def _controler_ajouts(te, ts, sens, pe, frac, dist0, spread) -> list[str]:
    n = te.shape[0]
    o = np.argsort(te, kind="stable")
    te, ts, sens, pe, frac, dist0, spread = (x[o] for x in (te, ts, sens, pe, frac, dist0, spread))
    if n < 2 or (te[1:] >= np.maximum.accumulate(ts)[:-1]).all() and (te[1:] > te[:-1]).all():
        return []                                      # jamais deux positions en même temps
    contre = np.full(n, -np.inf)                       # de combien la pire position de même sens perd, en points (milieu)
    oppose = np.full(n, -np.inf)                       # de même pour la pire position de sens opposé
    etale = np.zeros(n)                                # morceau suivant d'un trade découpé : de combien il est pris moins cher
    for s in (1, -1):
        k, i = sens == s, sens == -s
        contre[k] = _pire_prix_ouvert(te[k], ts[k], s * pe[k], te[k], DELAI_PAQUET + 1) - s * pe[k]
        proche = _pire_prix_ouvert(te[k], ts[k], s * pe[k], te[k], 0) - s * pe[k]
        loin = proche > np.maximum(ECART_MORCEAUX * dist0[k], SPREADS_MORCEAUX * spread[k])
        contre[k] = np.where(loin, proche, contre[k])  # pris presque ensemble, mais à un prix bien trop différent
        i_k = np.flatnonzero(k)
        a, b = i_k[:-1], i_k[1:]
        suite = (te[b] > te[a]) & (te[b] <= te[a] + DELAI_PAQUET) & (ts[a] > te[b])
        etale[b[suite]] = (s * (pe[a] - pe[b]))[suite]
        oppose[i] = _pire_prix_ouvert(te[k], ts[k], s * pe[k], te[i], 0) - s * pe[i]
    eps = 1e-9 * pe + 1e-12
    w = frac / _taille_de_reference(frac)              # poids de chaque ordre, en ordres de taille normale
    total, carres = float(w.sum()), float((w * w).sum())

    inf = []
    # découper un trade se décide d'avance : les morceaux suivants tombent à un prix meilleur ou pire, au hasard du marché.
    # S'ils ne viennent presque que lorsque le prix recule, c'est une moyenne à la baisse, si rapide soit-elle.
    moins, plus = w[(etale > eps) & (contre <= eps)], w[etale < -eps]
    m, p = float(moins.sum() + plus.sum()), PART_MORCEAUX_EN_PERTE
    if float(moins.sum()) > max(3.0, p * m + 2.33 * float(np.sqrt(p * (1 - p) * ((moins * moins).sum() + (plus * plus).sum())))):
        inf.append(f"grille / moyenne à la baisse : {moins.shape[0]} ordres ajoutés en moins de {DELAI_PAQUET + 1} secondes, presque "
                   f"toujours quand la position perd ({100 * float(moins.sum()) / m:.0f} % des ajouts, plafond {100 * p:.0f} %)")
    # une position « perd » quand le nouvel ordre est pris à un prix pire que le sien : le marché a vraiment bougé contre
    # elle (le spread seul, que toute position paie à l'ouverture, ne compte pas)
    for ecart, nom in ((contre, "grille / moyenne à la baisse : {} ordres ajoutés dans le sens d'une position en perte"),
                       (oppose, "couverture d'une perte : {} ordres de sens opposé ouverts pendant qu'une position perd")):
        perd, profond = ecart > eps, ecart > np.maximum(eps, 0.5 * dist0)
        if (perd.sum() > max(5, 0.02 * n) or float(w[perd].sum()) > _limite(total, PART_AJOUT_PERTE, carres)
                or float(w[profond].sum()) > _limite(total, PART_AJOUT_PROFOND, carres)):
            inf.append(nom.format(int(perd.sum())) + f", soit {100 * float(w[perd].sum()) / total:.1f} % de l'exposition")
    return inf


# ------------------------------------------------------------------ la taille et les pertes
def _reunir(te, ts, sens, frac, r, dist, objectif) -> tuple:
    """Réunit les morceaux d'une même prise de position : ordres de même sens, entrés à moins de DELAI_PAQUET secondes l'un
    de l'autre et ouverts en même temps. `dist`, `objectif` : distances du stop et de l'objectif, en part du prix. Rend
    (entrée, sortie, taille totale, résultat, positions déjà ouvertes, risque au stop, genre de trade)."""
    o = np.lexsort((ts, te, sens))
    te, ts, sens, frac, r, dist, objectif = (x[o] for x in (te, ts, sens, frac, r, dist, objectif))
    nouveau = np.r_[True, sens[1:] != sens[:-1]]
    # fin la plus tardive vue jusque-là, sens par sens (le décalage sépare les deux sens)
    rang = (np.cumsum(nouveau) - 1) * (int(ts.max() - te.min()) + 1)
    fin = np.maximum.accumulate(ts + rang) - rang
    nouveau[1:] |= (te[1:] > te[:-1] + DELAI_PAQUET) | ((te[1:] >= fin[:-1]) & (te[1:] != te[:-1]))
    d = np.flatnonzero(nouveau)
    e, f = te[d], np.maximum.reduceat(ts, d)
    ouverts = np.searchsorted(np.sort(e), e, side="left") - np.searchsorted(np.sort(f), e, side="right")
    taille, risque = np.add.reduceat(frac, d), np.add.reduceat(frac * dist, d)
    # genre de trade : rapport objectif / stop, arrondi (un écart minuscule ne fait pas un autre genre de trade)
    vise = np.add.reduceat(frac * objectif, d)
    connu = np.isfinite(vise) & (vise > 0) & (risque > 0)
    genre = np.where(connu, np.log(np.where(connu, vise, 1.0) / np.where(connu, risque, 1.0)), np.nan)
    genre = np.round(np.where(connu, genre, genre[connu].mean() if connu.any() else 0.0) / PAS_GENRE) * PAS_GENRE
    return e, f, taille, np.add.reduceat(r, d), np.maximum(ouverts, 0), risque, genre


def _sans_le_genre(y: np.ndarray, controles: list, x: np.ndarray, genre: np.ndarray) -> np.ndarray:
    """Retire de y ce que le genre du trade (rapport objectif / stop) explique. Le lien entre genre et taille est mesuré
    sur les seuls trades SANS perte avant eux : changer d'objectif après une perte ne peut donc pas excuser la hausse."""
    ref = ~x
    if ref.sum() < 10 or np.ptp(genre[ref]) < 1e-9:
        return y
    g = np.clip(genre, genre[ref].min(), genre[ref].max()) - genre[ref].mean()
    g = np.column_stack([g, g * g])
    c = np.column_stack([np.ones(y.shape[0]), *controles, g])[ref]
    c[:, 1:] -= c[:, 1:].mean(axis=0)
    return y - g @ np.linalg.lstsq(c.T @ c, c.T @ y[ref], rcond=1e-10)[0][-2:]


def _ecart_net(v: np.ndarray, x: np.ndarray) -> float:
    """Écart des moyennes de v quand x est vrai ou faux ; 0 s'il ne dépasse pas Z_TAILLE écarts-types (peu de trades)."""
    a, b = v[x], v[~x]
    h = float(a.mean() - b.mean())
    return h if h > Z_TAILLE * np.sqrt(a.var() / a.shape[0] + b.var() / b.shape[0]) else 0.0


def _hausse(y: np.ndarray, controles: list, x: np.ndarray, jour: np.ndarray, genre: np.ndarray, haute: np.ndarray,
            prouver: bool = True) -> float:
    """Hausse moyenne de y (logarithme de la taille) quand x est vrai, à contrôles égaux ; 0 si elle n'est pas prouvée.
    `haute` : taille des grosses mises récentes. La hausse doit se voir aussi sans contrôle, sur la taille elle-même ou par
    rapport à ces grosses mises : réduire sa taille après des pertes (prudence) n'est pas l'augmenter le reste du temps."""
    n, n1 = y.shape[0], int(x.sum())
    seuil = np.log(HAUSSE_TAILLE)
    if n < 10 or min(n1, n - n1) < 2:
        return 0.0
    y = _sans_le_genre(y, controles, x, genre)
    if not any(_ecart_net(v, x) > seuil for v in (y, y - haute)):
        return 0.0
    c = np.column_stack(controles)
    c = np.column_stack([np.ones(n), c - c.mean(axis=0)])
    a = np.column_stack([y, x.astype(np.float64)])
    reste = a - c @ np.linalg.lstsq(c.T @ c, c.T @ a, rcond=1e-10)[0]
    ey, ex = reste[:, 0], reste[:, 1]
    vx = float(ex @ ex)
    if vx < 1e-6 * n:                                  # la perte se déduit des tailles : rien à comparer
        return 0.0
    h = float(ex @ ey) / vx
    if h <= seuil or not prouver:
        return h if h > seuil else 0.0
    bruit = ey - h * ex
    if h <= Z_TAILLE * np.sqrt(float(bruit @ bruit) / max(n - c.shape[1] - 1, 1) / vx):
        return 0.0
    m = min(n1, n - n1)
    if m >= PEU:
        # somme par journée : dans une journée, les tailles et les résultats vont ensemble (heure, volatilité)
        _, bloc = np.unique(jour, return_inverse=True)
        if bloc[-1] + 1 < PEU:
            bloc = np.arange(n) * min(PEU, n) // n
        u = np.bincount(bloc, ex * ey)
        return h if float(u.sum()) > Z_ROBUSTE * np.sqrt(float(u @ u)) else 0.0
    # peu de pertes (ou peu de gains) : combien de tirages au sort de m trades feraient aussi bien ?
    signe = 1.0 if n1 == m else -1.0
    vu = signe * float(ey[x if n1 == m else ~x].sum())
    tirages = np.random.default_rng(20261222).integers(0, n, size=(N_PERMUTATIONS, m))
    p = (1 + int((signe * ey[tirages].sum(axis=1) >= vu - 1e-12).sum())) / (N_PERMUTATIONS + 1)
    return h if p < P_TAILLE else 0.0


def _taille_haute(v: np.ndarray, k: int) -> np.ndarray:
    """Rang i : 85e centile des k valeurs qui précèdent v[i] (la première est répétée au début) ; un rang de plus que v."""
    w = np.concatenate([np.full(k, v[0]), v])
    rang = int(RANG_HAUT * k)
    return np.partition(np.lib.stride_tricks.sliding_window_view(w, k), rang, axis=1)[:, rang]


def _hausses_apres_pertes(te, ts, taille, r, ouverts, genre, seulement: list | None = None) -> dict[str, float]:
    """Hausses de taille prouvées après chaque sorte de perte : {description: hausse du logarithme de la taille}.
    `seulement` : ne calculer que ces sortes de pertes, sans demander de preuve."""
    trouve: dict[str, float] = {}
    s = np.argsort(ts, kind="stable")
    ts_s, l_s, r_s = ts[s], np.log(taille[s]), r[s]
    if te.shape[0] < 10 or np.ptp(l_s) < np.log(1.01):
        return trouve                                  # taille constante
    e = np.argsort(te, kind="stable")
    te, l_e, ouverts, genre = te[e], np.log(taille[e]), ouverts[e].astype(np.float64), genre[e]
    connus = np.searchsorted(ts_s, te, side="right")   # trades déjà clôturés à l'entrée de chacun
    cl, cr, cp = (np.concatenate([[0.0], np.cumsum(x)]) for x in (l_s, r_s, r_s < 0))
    j_e, j_s = jour_de_seance(te), jour_de_seance(ts_s)
    # taille habituelle à cette heure de la journée (moyenne des autres trades de la même heure)
    heure = (te // 3600) % 24
    somme, nombre = np.bincount(heure, l_e, minlength=24)[heure], np.bincount(heure, minlength=24)[heure]
    autres = [np.where(nombre > 1, (somme - l_e) / np.maximum(nombre - 1, 1), l_e.mean())]
    if ouverts.any():
        autres += [ouverts, ouverts > 0]

    def essayer(nom, y, controles, x, jour, genre, haute):
        if seulement is None or nom in seulement:
            h = _hausse(y, controles, x, jour, genre, haute, prouver=seulement is None)
            if h > 0:
                trouve[nom] = h

    def moyenne(q, k):
        return (cl[q] - cl[np.maximum(q - k, 0)]) / np.minimum(q, k)

    hautes = _taille_haute(l_s, 20)

    for k in (*range(1, 11), 20, 50):
        ok = connus >= k
        q = connus[ok]
        if q.shape[0] < 10:
            break
        y = l_e[ok]
        controles = [l_s[q - 1], moyenne(q, 20)] + ([l_s[q - k], moyenne(q, k)] if k > 1 else []) + [a[ok] for a in autres]
        reste = j_e[ok], genre[ok], hautes[q]
        if k <= 10:
            essayer("la perte du dernier trade" if k == 1 else f"la perte du trade n − {k}", y, controles, r_s[q - k] < 0, *reste)
        if k in (2, 3, 5, 10, 20, 50):
            essayer(f"une perte cumulée sur {k} trades", y, controles, cr[q] - cr[q - k] < 0, *reste)
        if k in (2, 3, 5):
            essayer(f"une série de {k} pertes", y, controles, cp[q] - cp[q - k] == k, *reste)
    # la journée en cours : ce qu'elle a déjà rapporté ou perdu
    debut = np.searchsorted(j_s, j_e, side="left")
    ok = connus > debut
    q = connus[ok]
    if q.shape[0] >= 10:
        essayer("une perte dans la journée", l_e[ok], [l_s[q - 1], moyenne(q, 20)] + [a[ok] for a in autres],
                cr[q] - cr[debut[ok]] < 0, j_e[ok], genre[ok], hautes[q])
    # la veille, les journées et la semaine précédentes : la taille moyenne de la journée, de la semaine
    for unite, longueurs, cle in (("journée", (1, 2, 5), j_e), ("semaine", (1,), (j_e + 3) // 7)):
        cles, rang = np.unique(cle, return_inverse=True)
        premier = np.searchsorted(cle, cles, side="left")
        m, g = (np.bincount(rang, v) / np.bincount(rang) for v in (l_e, genre))
        cm, hm = np.concatenate([[0.0], np.cumsum(m)]), _taille_haute(m, 10)
        avant = cr[np.searchsorted(j_s, j_e[premier] if unite == "journée" else cles * 7 - 3, side="left")]
        for k in longueurs:                            # `avant` : résultat cumulé avant chaque journée ou semaine
            i = np.arange(k, cles.shape[0])
            if i.shape[0] < 10:
                break
            controles = [m[i - 1], (cm[i] - cm[np.maximum(i - 10, 0)]) / np.minimum(i, 10)]
            if k > 1:
                controles += [m[i - k], (cm[i] - cm[i - k]) / k]
            essayer(f"une {unite} perdante" if k == 1 else f"une perte sur {k} journées", m[i], controles,
                    avant[i] - avant[i - k] < 0, i, g[i], hm[i])
    return trouve


def _controler_tailles(te, ts, sens, frac, r, dist, objectif) -> list[str]:
    fixe = np.ptp(np.log(frac)) < 1e-9 and np.ptp(np.log(np.maximum(dist, 1e-12))) < np.log(1.01)
    if fixe and (te[np.argsort(te)][1:] >= np.sort(ts)[:-1]).all():
        return []                                      # une seule taille, un seul stop, une position à la fois
    trades = _reunir(te, ts, sens, frac, r, dist, objectif)
    vues = [trades]
    normal = trades[2] >= TAILLE_POUSSIERE * _taille_de_reference(trades[2])
    if not normal.all():                               # sans les poussières glissées entre deux vrais trades
        vues.append(tuple(x[normal] for x in trades))
    for e, f, taille, res, ouverts, risque, genre in vues:
        s = np.argsort(f, kind="stable")
        capital = np.concatenate([[1.0], np.cumprod(np.maximum(1.0 + res[s], 1e-6))])
        capital = np.maximum(capital, 1e-300)[np.searchsorted(f[s], e, side="right")]
        # la taille, puis le risque pris (taille × distance du stop) : élargir le stop après une perte, c'est aussi miser plus
        for quoi, mise in (("la taille", taille), ("le risque au stop", np.maximum(risque, 1e-300))):
            hausses = _hausses_apres_pertes(e, f, mise, res, ouverts, genre)
            if not hausses:
                continue
            # en lots : la mise multipliée par le capital du moment (capital réinvesti)
            en_lots = _hausses_apres_pertes(e, f, mise * capital, res, ouverts, genre, seulement=list(hausses))
            hausses = {k: h for k, h in hausses.items() if k in en_lots}
            if hausses:
                nom = max(hausses, key=hausses.get)
                return [f"martingale / lot augmenté après une perte : à tailles précédentes égales, {quoi} est multiplié"
                        f"{'e' if quoi == 'la taille' else ''} par {np.exp(hausses[nom]):.2f} après {nom}"]
    return []


# ------------------------------------------------------------------ le juge
def facteur_refuse(spread_x) -> str | None:
    """Raison de refuser ce facteur des spreads (None s'il est bon). Sans plafond, un facteur trop grand éteindrait la garde du spread."""
    if isinstance(spread_x, bool) or not isinstance(spread_x, (int, float)) or not 1.0 <= spread_x <= SPREAD_X_MAX:
        return f"facteur des spreads invalide : {spread_x!r} (un nombre de 1 à {SPREAD_X_MAX:g})"
    return None


def controler(tr, spread_x: float = 1.0) -> list[str]:
    """tr : DataFrame des ordres. Renvoie la liste des infractions (vide si tout est propre). `spread_x` : facteur par lequel les
    spreads de cette liste ont été gonflés (frais durs) ; seuls les deux plafonds de vraisemblance du spread sont multipliés."""
    refus = facteur_refuse(spread_x)
    if refus:
        return [refus]
    inf: list[str] = []
    n = len(tr)
    if n == 0:
        return inf
    manquantes = [c for c in COLONNES + OBLIGATOIRES if c not in tr]
    if "sl_initial" in manquantes:
        inf.append("stop absent : colonne sl_initial manquante")
    if manquantes:
        return inf + [f"colonnes obligatoires absentes : {manquantes}"]
    doubles = sorted({str(c) for c in tr.columns[tr.columns.duplicated()]})
    if doubles:
        return [f"colonnes en double : {doubles}"]
    v = {c: _nombre(tr, c) for c in COLONNES + ("sl_initial", "sl_final", "cout_spread_frac")}
    for nom in ("t_entree", "t_sortie"):
        if not np.isfinite(v[nom]).all():
            return [f"exécution impossible : {nom} absent ou non fini"]
    sens = v["sens"]
    if not np.isin(sens, (-1.0, 1.0)).all():
        # ni +1 ni −1 (1,9 ou une valeur absente par exemple) : rien de ce qui suit n'aurait de sens
        return [f"sens invalide (ni +1 ni -1) sur {int((~np.isin(sens, (-1.0, 1.0))).sum())} ordres"]
    te, ts, sens = v["t_entree"].astype(np.int64), v["t_sortie"].astype(np.int64), sens.astype(np.int64)
    pe, ps, frac = v["prix_entree"], v["prix_sortie"], v["fraction"]
    spread_frac = v["cout_spread_frac"]
    frais = _nombre(tr, "frais_frac") if "frais_frac" in tr else np.zeros(n)

    # --- valeurs sans lesquelles rien ne peut être contrôlé
    if (ts < te).any():
        inf.append(f"exécution impossible : {int((ts < te).sum())} sorties avant l'entrée")
    if not (np.isfinite(pe) & np.isfinite(ps) & (pe > 0) & (ps > 0)).all():
        inf.append("exécution impossible : prix nuls, négatifs ou non finis")
    if not (np.isfinite(frac) & (frac > 0)).all():
        inf.append("taille invalide (fraction du capital nulle, négative ou non finie)")
    if not np.isfinite(frais).all():
        inf.append("frais_frac : valeurs absentes ou non finies")
    for nom in ("sl_final", "cout_spread_frac"):
        k = int((~np.isfinite(v[nom])).sum())
        if k:
            inf.append(f"{nom} : {k} valeurs absentes ou non finies")
    if (spread_frac < 0).any():
        inf.append(f"cout_spread_frac négatif sur {int((spread_frac < 0).sum())} ordres")
    motif = tr["motif"].astype(object)
    vide = motif.isna().to_numpy(bool) | (motif.astype(str).str.strip() == "").to_numpy(bool)
    if vide.any():
        inf.append(f"motif de sortie absent sur {int(vide.sum())} ordres")
    if inf:
        sans_stop = ~np.isfinite(v["sl_initial"]) | (v["sl_initial"] <= 0)
        return inf + ([f"stop absent sur {int(sans_stop.sum())} ordres"] if sans_stop.any() else [])
    gap = motif.astype(str).str.lower().str.contains("gap", regex=False).to_numpy(bool)

    marque = marques_possibles(tr, ts - te)
    excuse = marque & (not _trop_nombreux(marque, frac, PART_SILENCE))
    inf += _controler_stops(sens, pe, ps, frac, v["sl_initial"], v["sl_final"], spread_frac, gap, te, ts, excuse, spread_x)

    # --- positions gardées d'une séance à l'autre / pertes laissées ouvertes
    gardee = jour_de_seance(te) != jour_de_seance(ts)
    sans_marque, piegees = int((gardee & ~marque).sum()), int((gardee & marque).sum())
    if sans_marque:
        inf.append(f"perte laissée ouverte : {sans_marque} positions gardées d'une séance à l'autre sans arrêt imprévu de la source (colonne `silence` ; "
                   f"une marque ne vaut que pour un ordre de plus de {SILENCE_MIN_S} s et d'au plus {SILENCE_MAX_S / 86400:g} jours)")
    if _trop_nombreux(gardee & marque, frac, PART_SILENCE_SEANCE):
        inf.append(f"perte laissée ouverte : {piegees} positions gardées d'une séance à l'autre par un arrêt de la source, soit {100 * piegees / n:.1f} % des "
                   f"ordres et {100 * float(frac[gardee & marque].sum() / frac.sum()):.1f} % de l'exposition (plafond {100 * PART_SILENCE_SEANCE:g} %) : l'horaire habituel de la source n'est pas fiable pour cet indice, ou "
                   "la stratégie vise ses arrêts")
    # une valeur absente compte comme « encore ouverte » : dans le doute, la prudence
    ouvert = tr["ouvert_fin"].astype(object).where(tr["ouvert_fin"].notna(), True).to_numpy(bool) if "ouvert_fin" in tr else np.zeros(n, bool)
    perd = sens * (ps - pe) < 0
    ouvertes = ouvert & perd
    # une ou deux positions prises par la fin du test sont permises ; au-delà, en nombre d'ordres ou en part de l'exposition
    # (des ordres poussières ne relèvent pas le nombre permis : les ordres de taille normale sont comptés entre eux)
    normaux = frac >= TAILLE_POUSSIERE * _taille_de_reference(frac)
    if ouvertes.sum() > max(2, PART_OUVERTES_FIN * n) or (ouvertes & normaux).sum() > max(2, PART_OUVERTES_FIN * normaux.sum()) \
            or (ouvertes.sum() > 2 and _trop_nombreux(ouvertes, frac, PART_OUVERTES_FIN)):
        inf.append(f"perte laissée ouverte : {int(ouvertes.sum())} positions encore ouvertes en perte à la fin du test, soit "
                   f"{100 * float(frac[ouvertes].sum() / frac.sum()):.1f} % de l'exposition")

    dist0 = np.where(np.isfinite(v["sl_initial"]), np.abs(pe - v["sl_initial"]), 0.0)
    inf += _controler_ajouts(te, ts, sens, pe, frac, dist0, np.minimum(spread_frac, SPREAD_MAX) * pe)
    objectif = sens * (_nombre(tr, "tp") - pe) / pe if "tp" in tr else np.full(n, np.nan)
    inf += _controler_tailles(te, ts, sens, frac, frac * (sens * (ps - pe) / pe - frais), dist0 / pe, objectif)
    return inf
