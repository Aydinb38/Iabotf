"""La table des variables : un nom, une primitive, ses arguments. Rien d'autre ne definit une variable.

    evaluer(S, T)          Python : appelle les primitives, rend {nom: colonne float64}
    mql5()                 ecrit le bloc MQL5 qui calcule les memes variables (genere/Variables.mqh)
    historique(noms)       (journees precedentes entieres, bougies) que le robot doit avoir avant de decider

`unites` : arguments pris dans d'autres lignes de la table (volatilite, niveau de prix) ou un nombre ecrit ici.
Une ligne `interne` sert aux autres lignes et n'est pas donnee au modele (un prix n'est pas une variable de modele).
`origine` : pour les variables de labo/banc/indicateurs.py, ce qui change :
    "meme"     meme definition (seul le logarithme devient le logarithme portable) ;
    "unite"    meme formule, mais divisee par la nouvelle volatilite ;
    "change"   autre definition, expliquee dans `raison`.
Les colonnes sont en float64 des deux cotes. Le second indice (T) est facultatif : sans lui, ses variables manquent.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np
from numba import njit

from . import primitives
from .primitives import ARGUMENTS, PRIMITIVES, Serie


@dataclass(frozen=True)
class Variable:
    nom: str
    primitive: str
    args: tuple = ()
    unites: tuple = ()
    interne: bool = False
    origine: str = "nouvelle"
    raison: str = ""


def _v(nom, primitive, *args, u=(), **k):
    return Variable(nom, primitive, args, (u,) if isinstance(u, (str, float)) else tuple(u), **k)


def _i(nom, primitive, *args, u=()):
    return _v(nom, primitive, *args, u=u, interne=True)


TABLE = [
    # --- volatilites (unites). Demi-vies d'aujourd'hui 10 et 45 bougies = fenetres 29 et 130 ; 360 : moyenne simple de meme age moyen
    _i("u10", "vol_expo", 29), _i("u45", "vol_expo", 130), _i("u360", "vol_realisee", 1040), _i("u15", "vol_realisee", 15),
    _i("u_jour", "unite_bloc", 0, u="u360"), _i("u_seance", "unite_bloc", 1, u="u360"),
    # --- niveaux de prix
    _i("n_ouv_jour", "ouverture_bloc", 0), _i("n_haut_jour", "haut_bloc", 0), _i("n_bas_jour", "bas_bloc", 0),
    _i("n_moy_jour", "moyenne_bloc", 0, 0), _i("n_moyt_jour", "moyenne_bloc", 0, 1),
    _i("n_ouv_seance", "ouverture_bloc", 1), _i("n_haut_seance", "haut_bloc", 1), _i("n_bas_seance", "bas_bloc", 1),
    _i("n_moy_seance", "moyenne_bloc", 1, 0), _i("n_moyt_seance", "moyenne_bloc", 1, 1),
    _i("n_haut_veille", "niveau_passe", 1, 0), _i("n_bas_veille", "niveau_passe", 1, 1), _i("n_clot_veille", "niveau_passe", 1, 2),
    _i("n_haut_sp", "niveau_passe", 2, 0), _i("n_bas_sp", "niveau_passe", 2, 1), _i("n_clot_sp", "niveau_passe", 2, 2),
    _i("n_haut_nuit", "niveau_passe", 3, 0), _i("n_bas_nuit", "niveau_passe", 3, 1), _i("n_ouv_nuit", "niveau_passe", 3, 3),
    _i("n_expo20", "expo_prix", 20), _i("n_expo60", "expo_prix", 60), _i("n_expo240", "expo_prix", 240),
    # --- lignes d'essai : primitives que les variables n'appellent pas directement (jamais ecrites dans le robot)
    _i("e_moyenne60", "moyenne", 60), _i("e_ecart_type60", "ecart_type", 60), _i("e_haut60", "plus_haut", 60), _i("e_bas60", "plus_bas", 60),
    # --- variations recentes, en ecarts-types
    *[_v(f"z{k}", "variation", k, u="u45", origine="unite") for k in (0, 1, 2, 3, 5, 10, 15, 30, 60, 120, 240)],
    # --- place dans la fourchette, largeur, compression
    *[_v(f"pos{k}", "place", k, origine="meme") for k in (15, 60, 240)],
    *[_v(f"larg{k}", "largeur", k, u="u45", origine="unite") for k in (15, 60, 240)],
    _v("comp5_60", "compression", 5, 60), _v("comp15_120", "compression", 15, 120), _v("comp30_240", "compression", 30, 240),
    # --- moyennes : exces et retour, repli dans la tendance
    *[_v(f"score_z{k}", "score_z", k) for k in (20, 60, 240)],
    *[_v(f"d_expo{k}", "distance", u=(f"n_expo{k}", "u45")) for k in (20, 60, 240)],
    *[_v(f"pente{k}", "pente", k, u="u45") for k in (15, 60, 240)],
    _v("etendue_moy14", "etendue_moyenne", 14, u="u45"),
    _v("rang_prix240", "rang", 0, 240), _v("rang_etendue120", "rang", 1, 120), _v("rang_ticks60", "rang", 2, 60),
    # --- la journee et la veille
    _v("d_moy_jour", "distance", u=("n_moy_jour", "u_jour"), origine="unite"),
    _v("d_moyt_jour", "distance", u=("n_moyt_jour", "u_jour")),
    _v("d_ouv_jour", "distance", u=("n_ouv_jour", "u_jour"), origine="unite"),
    _v("d_haut_jour", "distance", u=("n_haut_jour", "u_jour"), origine="unite"),
    _v("d_bas_jour", "distance", u=("n_bas_jour", "u_jour"), origine="unite"),
    *[_v(f"d_{q}_veille", "distance", u=(f"n_{q}_veille", "u360"), origine="unite",
         raison="et 30 fois plus grande : le diviseur fixe de 30 est retire (il ne change aucun decoupage d'arbre)") for q in ("clot", "haut", "bas")],
    _v("gap_jour", "ecart_ouverture", 0, u="u360"),
    # --- la seance principale, la precedente, la nuit
    _v("d_ouv_seance", "distance", u=("n_ouv_seance", "u_seance"), origine="change",
       raison="manquante hors seance (0 aujourd'hui) ; unite d'apres le nombre de bougies, plus d'apres les minutes"),
    _v("d_haut_seance", "distance", u=("n_haut_seance", "u_seance")), _v("d_bas_seance", "distance", u=("n_bas_seance", "u_seance")),
    _v("d_moy_seance", "distance", u=("n_moy_seance", "u_seance")), _v("d_moyt_seance", "distance", u=("n_moyt_seance", "u_seance")),
    *[_v(f"d_{q}_sp", "distance", u=(f"n_{q}_sp", "u360")) for q in ("haut", "bas", "clot")],
    *[_v(f"d_{q}_nuit", "distance", u=(f"n_{q}_nuit", "u360")) for q in ("haut", "bas", "ouv")],
    _v("gap_seance", "ecart_ouverture", 1, u="u360"),
    _v("z_bruit", "bruit", 1, 14, 5, origine="change",
       raison="manquante sans reference (0 aujourd'hui) ; les 14 journees precedentes doivent toutes etre dans l'historique ; une minute "
              "passee sans bougie prend la derniere bougie connue (10 minutes au plus) au lieu d'etre ignoree"),
    _v("z_bruit_jour", "bruit", 0, 14, 5),
    # --- regimes de volatilite et cout
    _v("lv_10_45", "rapport_log", u=("u10", "u45"), origine="unite"), _v("lv_45_360", "rapport_log", u=("u45", "u360"), origine="unite"),
    _v("lv_15_360", "rapport_log", u=("u15", "u360")),
    _v("l_sigma_pb", "rapport_log", u=("u45", 1e-4), origine="unite"),
    _v("cout_sigma", "cout", 1, u="u45", origine="change",
       raison="spread moyen de la derniere bougie finie, vu dans les ticks ; aujourd'hui : demi-spread du modele de couts, calcule avec une "
              "agitation entretenue de seconde en seconde depuis le debut du mois (etat cache)"),
    # --- forme des dernieres bougies
    *[_v(f"{n}{k}", "forme", k, q, origine="meme") for k in (1, 5) for q, n in enumerate(("corps", "meche_h", "meche_b"))],
    *[_v(f"etendue{k}", "largeur", k, u="u45", origine="unite") for k in (1, 5)],
    # --- mouvement
    *[_v(f"eff{k}", "efficacite", k, origine="meme") for k in (10, 30)], _v("eff120", "efficacite", 120),
    *[_v(f"hausses{k}", "part_hausses", k, origine="meme") for k in (5, 10)],
    _v("suite10", "suite", 10),
    *[_v(f"faux_{n}{a}_{b}", "fausse_cassure", a, b, q, u="u45") for a, b in ((3, 30), (10, 120)) for q, n in enumerate(("haut", "bas"))],
    # --- ticks
    _v("vitesse3", "rapport_habitude", 2, 3, 10, 5), _v("vitesse15", "rapport_habitude", 2, 15, 10, 5),
    _v("etendue_hab5", "rapport_habitude", 1, 5, 10, 5), _v("spread_hab3", "rapport_habitude", 3, 3, 10, 5),
    *[_v(f"deseq{k}", "desequilibre", k) for k in (1, 5, 15)],
    # --- saison
    _v("min_jour", "minute_jour", origine="meme"), _v("min_heure", "minute_heure", origine="meme"), _v("jour_sem", "jour_de_semaine", origine="meme"),
    _v("phase", "phase", origine="change", raison="remplace en_seance (0 ou 1) : 0 avant la seance principale, 1 pendant, 2 apres"),
    _v("min_seance", "minute_de_seance", origine="change", raison="manquante hors seance (-1 aujourd'hui)"),
    _v("min_depuis_ouv", "fenetre_courtier", 0, origine="change", raison="manquante courtier ferme (-1 aujourd'hui) ou calendrier depasse"),
    _v("min_avant_ferm", "fenetre_courtier", 1, origine="change", raison="manquante courtier ferme (-1 aujourd'hui) ou calendrier depasse"),
    _v("trou_min", "trou", origine="meme"), _v("perdu60", "temps_perdu", 60), _v("perdu240", "temps_perdu", 240),
    # --- second indice
    *[_v(f"autre{k}", "autre_variation", k, 120) for k in (1, 5, 15, 60)], *[_v(f"avance{k}", "avance_autre", k, 120) for k in (1, 5, 15)],
]
REMPLACEES = {"en_seance": "phase"}              # noms d'aujourd'hui qui n'existent plus

PAR_NOM = {v.nom: v for v in TABLE}
NOMS = [v.nom for v in TABLE if not v.interne]


def _faute(v: Variable, vus: set) -> str:
    """Ce qui ne va pas dans une ligne de la table (vide : rien). `vus` : les noms des lignes placees au-dessus."""
    if not isinstance(v.nom, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", v.nom):
        return "nom impossible en MQL5 : lettres sans accent, chiffres et _, une lettre d'abord, 40 signes au plus"
    if v.nom in vus:
        return "une autre ligne porte deja ce nom"
    if v.primitive not in PRIMITIVES:
        return f"primitive inconnue : {v.primitive}"
    nb, _, _ = PRIMITIVES[v.primitive]
    if len(v.unites) != nb:
        return f"{len(v.unites)} unites au lieu de {nb}"
    for u in v.unites:
        if isinstance(u, str) and u not in vus:
            return f"unite {u} : a definir plus haut dans la table"
        if not isinstance(u, str) and not (type(u) is float and math.isfinite(u) and u > 0.0):
            return f"unite {u!r} : un nom, ou un nombre a virgule fini et positif"
    permis = ARGUMENTS[v.primitive]
    if len(v.args) != len(permis):
        return f"{len(v.args)} arguments au lieu de {len(permis)}"
    for a, p in zip(v.args, permis):
        if type(a) is not int:
            return f"argument {a!r} : un entier est attendu"
        if isinstance(p, tuple) and a not in p:
            return f"code {a} : pris dans {p}"
        if not isinstance(p, tuple) and not p <= a <= ARGUMENT_MAX:
            return f"argument {a} : entre {p} et {ARGUMENT_MAX}"
    return ""


ARGUMENT_MAX = 100_000              # une fenetre plus longue est une faute de frappe (et 10 fois elle doit tenir dans un int de MQL5)


def verifier(table: list) -> None:
    """Refuse une table dont une ligne lirait la bougie en cours ou l'avenir (fenetre nulle ou negative), un code inconnu, un nom impossible."""
    vus = set()
    for v in table:
        faute = _faute(v, vus)
        if faute:
            raise ValueError(f"table des variables, ligne {v.nom} : {faute}")
        vus.add(v.nom)


verifier(TABLE)


# ------------------------------------------------------------------------------------------------------------ Python
def _boucle(f, nb: int, second: bool):
    """Boucle simple sur les bougies pour une primitive (compilee une fois par primitive)."""
    if second:
        @njit(error_model="numpy")
        def g(S, T, j0, j1, r, args):
            for j in range(j0, j1):
                r[j - j0] = f(S, j, T, *args)
    elif nb == 0:
        @njit(error_model="numpy")
        def g(S, j0, j1, r, args):
            for j in range(j0, j1):
                r[j - j0] = f(S, j, *args)
    elif nb == 1:
        @njit(error_model="numpy")
        def g(S, j0, j1, r, u, args):
            for j in range(j0, j1):
                r[j - j0] = f(S, j, u[j - j0], *args)
    else:
        @njit(error_model="numpy")
        def g(S, j0, j1, r, u, w, args):
            for j in range(j0, j1):
                r[j - j0] = f(S, j, u[j - j0], w[j - j0], *args)
    return g


_boucles: dict = {}


def evaluer(S: Serie, T: Serie | None = None, j0: int = 0, j1: int | None = None, noms=None, module=primitives, internes: bool = False,
            chrono: dict | None = None) -> dict:
    """Colonnes float64 {nom: valeurs aux bougies j0..j1-1}. `noms` : seulement ces variables (et ce dont elles ont besoin)."""
    import time
    j1 = len(S.t) if j1 is None else j1
    T = primitives.vide() if T is None else T
    voulus = set(NOMS if noms is None else noms)
    besoin = set()

    def ajouter(n):
        if n not in besoin:
            besoin.add(n)
            for u in PAR_NOM[n].unites:
                if isinstance(u, str):
                    ajouter(u)
    for n in voulus:
        ajouter(n)
    if internes:
        voulus |= besoin
    col = {}
    for v in TABLE:
        if v.nom not in besoin:
            continue
        nb, second, _ = PRIMITIVES[v.primitive]
        cle = (module, v.primitive)                       # le module, pas son id() : un id est repris par un autre module une fois efface
        if cle not in _boucles:
            _boucles[cle] = _boucle(getattr(module, v.primitive), nb, second)
        r = np.empty(j1 - j0)
        u = [col[x] if isinstance(x, str) else np.full(j1 - j0, float(x)) for x in v.unites]
        t0 = time.perf_counter()
        _boucles[cle](S, *([T] if second else []), j0, j1, r, *u, v.args)
        if chrono is not None:
            chrono[v.nom] = time.perf_counter() - t0
        col[v.nom] = r
    return {v.nom: col[v.nom] for v in TABLE if v.nom in voulus}


def historique(noms=None) -> tuple[int, int]:
    """(journees, bougies) : le tableau doit contenir la journee en cours et `journees` journees precedentes en entier, plus `bougies`
    bougies avant elles ; si journees = -1, seulement `bougies` bougies avant l'instant de decision."""
    d, b = -1, 0
    for n in (NOMS if noms is None else noms):
        for dd, bb in _historiques(PAR_NOM[n]):
            d, b = max(d, dd), max(b, bb)
    return d, b


def _historiques(v: Variable) -> list:
    r = [PRIMITIVES[v.primitive][2](*v.args)]
    for u in v.unites:
        if isinstance(u, str):
            r += _historiques(PAR_NOM[u])
    return r


def depart(S: Serie, j: int, noms=None) -> int:
    """Premiere bougie dont le calcul a besoin pour decider a la bougie j ; -1 si le tableau ne remonte pas assez loin."""
    k = j
    for d, b in {h for n in (NOMS if noms is None else noms) for h in _historiques(PAR_NOM[n])}:
        a = j
        if d >= 0:
            a = primitives.premier(S.jour, 0, j, S.jour[j])
            for _ in range(d):
                if a == 0:
                    return -1
                a = primitives.premier(S.jour, 0, a, S.jour[a - 1])
        k = min(k, a - b)
    return k if k >= 0 else -1


# -------------------------------------------------------------------------------------------------------------- MQL5
def _nombre(x) -> str:
    t = repr(float(x))
    return t if ("." in t or "e" in t) else t + ".0"


def _calculs(tout: bool) -> list:
    """Corps MQL5. tout = True : chaque ligne de la table est rendue, internes compris (programme d'essai)."""
    r, k = [], 0
    for v in TABLE:
        utile = any(v.nom in w.unites for w in TABLE)
        if v.interne and not (utile or tout):
            continue
        args = ["S", "j", *(["T"] if PRIMITIVES[v.primitive][1] else []),
                *[f"v_{u}" if isinstance(u, str) else _nombre(u) for u in v.unites], *map(str, v.args)]
        appel = f"{v.primitive}({','.join(args)})"
        if utile:
            r.append(f"   const double v_{v.nom}={appel};")
            appel = f"v_{v.nom}"
        if tout or not v.interne:
            r.append(f"   X[{k}]={appel};{' ' * max(1, 60 - len(appel))}// {v.nom}")
            k += 1
    return r


def mql5_essai() -> str:
    """Pour le programme d'essai seulement : toutes les lignes de la table, internes compris."""
    return "\n".join([f"#define NB_LIGNES {len(TABLE)}", "void CalculerLignes(const Serie &S,const int j,const Serie &T,double &X[])", "  {",
                      *_calculs(True), "  }",
                      "const int RANG_VARIABLES[NB_VARIABLES]={" + ",".join(str(i) for i, v in enumerate(TABLE) if not v.interne) + "};", ""])


def mql5() -> str:
    from .generer import AVIS
    d, b = historique()
    r = [AVIS + "//--- Source : la table de labo/portable/variables.py.",
         f"#define NB_VARIABLES {len(NOMS)}",
         f"const int HISTORIQUE_JOURNEES={d};       // journees precedentes entieres a avoir avant de decider",
         f"const int HISTORIQUE_BOUGIES={b};     // et bougies finies avant l'instant de decision (au moins)",
         "const string NOMS_VARIABLES[NB_VARIABLES]={" + ",".join(f'"{n}"' for n in NOMS) + "};",
         "//--- Variables a l'ouverture de la bougie j. S : l'indice du robot ; T : le second indice (T.nb=0 s'il n'y en a pas).",
         "void CalculerVariables(const Serie &S,const int j,const Serie &T,double &X[])", "  {"]
    return "\n".join([*r, *_calculs(False), "  }", ""])
