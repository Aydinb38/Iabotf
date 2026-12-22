"""JUGE — détection d'une stratégie (ou d'un calcul de variables) qui lit le futur.

Principe : une décision prise à l'instant T ne doit dépendre que de ce qui était connu à T, c'est-à-dire
    - toutes les secondes strictement antérieures à T, en entier ;
    - de la seconde de décision elle-même, seulement ce que porte son premier tick (le tick qui déclenche la
      décision dans MT5) : son heure, sa cotation d'ouverture, et les coûts calculés avec le passé (colonnes
      `sec`, `mo`, `agitation`, `demi` : voir labo/marche.py, COLONNES_LISIBLES_A_LA_DECISION).
On prend le générateur (fonction qui transforme les données de marché en décisions ou en variables), on le fait
tourner sur les vraies données, puis sur des données où TOUT ce qui suit T a été changé :
    - prix décalés par un saut (essayé dans les deux sens) puis une marche au hasard ;
    - plus haut, plus bas, clôture, nombre de ticks, glissement et spread source de la seconde de décision ;
    - nombre de ticks et spread de la source des secondes suivantes ;
    - secondes cotées : une partie des secondes suivantes est retirée ;
    - colonnes de coûts (agitation, demi-spread, glissement) recalculées sur ces données changées.
Les lignes datées ≤ T doivent être identiques au bit près. Si une seule change, le générateur a regardé après T.
Des essais « par troncature » (le marché s'arrête juste après l'ouverture de la seconde de décision, comme en
direct) complètent le contrôle.

Où coupe-t-on ? Sur des instants de décision répartis sur toute la période (de 2 % à 99,5 % des décisions), sur
des instants particuliers (première décision après une pause, dernière avant une pause, début d'heure), et sur
quelques secondes quelconques. Le tirage dépend de la sortie du générateur : on ne peut pas le prévoir.

LE GÉNÉRATEUR DOIT LIRE LE MARCHÉ QU'ON LUI DONNE. Pendant ses appels, toute lecture de prix par labo/donnees/acces.py
(donc par labo.marche.charger) est refusée, et les copies ne portent plus les dates de la période. Contrôle inverse :
après une coupe, la sortie DOIT changer dans une partie suffisante des essais (PART_CHANGE_MIN) ; une sortie qui ne
change pas vient d'une mémoire ou d'un fichier, et le test ne prouverait rien : refus. Une stratégie qui ne regarde
jamais les prix (toujours acheter à la même heure) est donc refusée aussi : il n'y a rien à vérifier chez elle.
Le marché ne porte que des clés connues (liste blanche) : tout autre rangement de données est refusé.

LIÉ AU CHAMPION (`juger_champion`, et la commande). Le rapport ne vaut que si le générateur est bien celui du champion :
  1. les décisions (.npz) sont rejouées sur toute la période et doivent redonner sa liste d'ordres (outils/temoin.py, `lier`) ;
  2. on tire N_FENETRES journées de séance entières, une par tranche de la période (journées sans trade comprises), plus
     les N_MEILLEURES journées les plus gagnantes du champion ;
  3. dans chacune, le générateur est relancé sur le vrai marché (un « élan » de jours de marché, puis la journée) ; ses
     décisions, passées par les règles d'admission et de portefeuille, doivent être EXACTEMENT celles du champion :
     instant, sens, objectif, stop, durée, et la taille si elle varie. Un ordre sans décision, ou une décision écartée
     sans raison (le champion n'aurait gardé que les bonnes), est un refus. Avant, le générateur est appelé une fois sur
     un marché entièrement faux : s'il garde des réponses en mémoire, elles ne sont plus celles du champion ;
  4. les coupes sont faites dans ces mêmes journées, au moins COUPES_MIN en tout.
Une seule journée et son élan sont en mémoire à la fois. Toute règle qui écarte des décisions (première heure des données,
pause après une perte...) doit être dans le générateur ou dans `f.portefeuille`, sinon le champion est refusé.

Ce que le générateur d'un champion doit être : une fonction `f(marche) -> colonnes` t_dec, sens, tp, sl, duree_max
[, fraction : obligatoire si la taille des ordres varie], qui peut porter ces renseignements :
    f.elan_jours   = 20                       jours de marché nécessaires avant la première décision (0 si absent)
    f.portefeuille = {"max_positions": 1}     règles données à labo.moteur.portefeuille (une position à la fois si absent)
    f.fichiers     = ["modeles/m1.txt"]       fichiers lus (modèle, réglages) : leurs empreintes vont dans le rapport

Ce que ce test NE VOIT PAS : une information du futur rangée d'avance (modèle entraîné sur toute la période, table
préparée, fichier) mélangée à un vrai calcul. Ce risque est porté par le protocole de marche en avant (entraînement
toujours avant le test) et, à l'étape 9, par la comparaison ligne à ligne entre les décisions du laboratoire et celles
de l'EA. Une triche qui ne touche qu'une petite part p des décisions échappe à N coupes avec une probabilité (1 − p)^N :
avec 50 coupes, 0,5 % pour p = 10 %, 8 % pour p = 5 % ; augmenter `n_coupes` pour un contrôle plus fin.

    from outils import causalite
    rapport = causalite.verifier(generateur, marche)       # rapport["causal"] doit être True (calcul de variables, essai)

    python outils/causalite.py --generateur labo.strategie.champion:decisions --symbole USTEC \
           --periode 2021-01-01 2025-12-01 --decisions d.npz --champion t.parquet --etape 4 --sortie rapports/etape4/causalite.json
    --generateur m:f       module et fonction du générateur
    --periode(s)           la période du champion (ou --periodes f.json : [["début", "fin"], ...])
    --decisions d.npz      les décisions réellement prises (format de outils/rejouer_ticks.lire_decisions)
    --champion t.parquet   la liste d'ordres du champion
    --coupes N             nombre de coupes sur des décisions (au moins 50)
    --regard-controle "…"  motif du regard si la période touche la zone de contrôle
Code retour : 0 si le générateur est celui du champion et ne lit pas le futur, 1 sinon (raison écrite dans le rapport).
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import hashlib
import json
import re
import sys
import zlib
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

GRAINE = 20261218
COLONNES_PRIX = ("mo", "mh", "ml", "mc")
COLONNES_BRUTES = ("sec", "mo", "mh", "ml", "mc", "n", "spread_source")
COLONNES_DERIVEES = ("agitation", "demi", "gliss")
COLONNES_CONNUES = COLONNES_BRUTES + COLONNES_DERIVEES
DATES = ("debut", "fin")     # renseignements retirés des copies : ils serviraient à relire les données ou de clé de mémoire
RENSEIGNEMENTS = DATES + ("symbole", "scenario", "multiplicateur_gliss", "mois_absents")
PART_CHANGE_MIN = 0.10       # part minimale des essais où la sortie change après la coupe (mesure : rapports/etape1/corrections/pieces.md)
ESSAIS_INVERSES_MIN = 5      # essais où la sortie a quelque chose après la coupe, pour pouvoir conclure
N_FENETRES = 25              # journées tirées, une par tranche de la période du champion
N_MEILLEURES = 5             # plus les journées les plus gagnantes : c'est là qu'une triche rare rapporte
COUPES_MIN = 50
ELAN_MAX = 120               # jours de marché : au-delà, la mémoire ne suffit plus
TOLERANCE_DECISION = 1e-6    # écart relatif admis sur l'objectif, le stop et la taille (moyennes lancées un peu plus tard)
PART_RETIREE = 0.30          # part des secondes retirées après la coupe
PAUSE_S = 600                # deux décisions séparées de plus de 10 minutes : pause (nuit, silence de la source)
LIMITES = ("ne voit pas une information du futur rangée d'avance (modèle entraîné sur toute la période, table, cache, "
           "fichier) : risque porté par la marche en avant et par la comparaison laboratoire / EA ; une triche sur une "
           "part p des décisions échappe à N coupes avec une probabilité (1 − p)^N")


# ------------------------------------------------------------------ marché : contrôle, perturbation, troncature

def _est_tableau(v, m: int) -> bool:
    if isinstance(v, (str, bytes, dict)):
        return False
    try:
        return hasattr(v, "__len__") and len(v) == m and np.asarray(v).ndim >= 1
    except Exception:
        return False


def cles_refusees(marche: dict) -> list[str]:
    """Liste blanche : colonnes connues (un nombre par seconde) et renseignements simples connus, rien d'autre. Rend les
    clés que le test refuse, parce qu'il ne saurait pas les modifier."""
    if not isinstance(marche, dict) or "sec" not in marche:
        return ["marché sans colonne « sec »"]
    m = np.shape(marche["sec"])[0] if np.ndim(marche["sec"]) == 1 else -1
    refus = []
    for c, v in marche.items():
        if c in COLONNES_CONNUES:
            ok = np.ndim(v) == 1 and np.shape(v)[0] == m and np.asarray(v).dtype.kind in "iuf"
        elif c == "multiplicateur_gliss":
            ok = isinstance(v, (int, float, np.integer, np.floating))
        elif c == "mois_absents":
            ok = isinstance(v, (list, tuple)) and all(isinstance(x, str) and re.fullmatch(r"\d{4}-\d{2}", x) for x in v)
        else:
            ok = c in RENSEIGNEMENTS and (v is None or (isinstance(v, str) and len(v) <= 40))
        if not ok:
            refus.append(str(c))
    return sorted(refus)


def _copie(marche: dict) -> dict:
    """Copie sans les dates de la période."""
    return {c: (np.array(v, copy=True) if isinstance(v, np.ndarray) else v) for c, v in marche.items() if c not in DATES}


@contextlib.contextmanager
def lectures_fermees():
    """Pendant les appels du générateur, aucune donnée de marché ne peut être relue. Rend la liste des tentatives (une
    tentative rattrapée par le générateur est vue quand même)."""
    from labo.donnees import acces
    garde, tentatives = acces._garde, []

    def refuser(d, f, motif, regard):
        tentatives.append(f"{motif} [{d}, {f})")
        raise PermissionError("lecture de données pendant le test de causalité : le générateur ne lit que le marché donné")

    acces._garde = refuser
    try:
        yield tentatives
    finally:
        acces._garde = garde


def _rhabiller(m: dict) -> dict:
    """Recalcule les colonnes de coûts sur le marché tel qu'il est (si le marché dit de quel indice il s'agit)."""
    if "symbole" in m:
        from labo import marche as _marche
        _marche.habiller(m, m["symbole"], m.get("scenario", "base"), m.get("multiplicateur_gliss", 1.0))
    return m


def perturber_apres(marche: dict, t_coupe: int, graine: int = GRAINE, signe: int = 0, retirer: float = PART_RETIREE) -> dict:
    """Copie du marché où tout ce qui suit l'instant t_coupe est modifié.

    La seconde qui contient la première cotation à partir de t_coupe garde son heure et son ouverture (connues à la
    décision) ; son plus haut, son plus bas, sa clôture, son nombre de ticks et toutes les secondes suivantes sont
    changés. `signe` : sens du saut de prix (+1, −1 ; 0 = tiré au hasard)."""
    sec = np.asarray(marche["sec"])
    m = sec.shape[0]
    k = int(np.searchsorted(sec, t_coupe, side="left"))
    out = _copie(marche)
    if k >= m:
        return _rhabiller(out)
    rng = np.random.default_rng([int(graine) % (2 ** 32), int(t_coupe) % (2 ** 32), 1 + int(np.sign(signe))])
    niveau = abs(float(np.asarray(marche["mc"], dtype=np.float64)[max(0, k - 1)]))
    pas = max(1e-9, 2e-5 * niveau)
    s = float(np.sign(signe)) if signe else float(rng.choice(np.array([-1.0, 1.0])))
    saut = s * max(0.005 * niveau, 1e-6)
    delta = np.clip(np.cumsum(rng.normal(0.0, pas, size=m - k)) + saut, -0.10 * niveau - 1e-6, 0.10 * niveau + 1e-6)
    ouverture = float(np.asarray(marche["mo"], dtype=np.float64)[k])
    for c in COLONNES_PRIX:
        if c in out:
            out[c] = np.asarray(out[c]).astype(np.float64, copy=True)
            out[c][k:] = out[c][k:] + delta
    if "mo" in out:
        out["mo"][k] = ouverture                              # la cotation de décision reste connue
        if "mh" in out:
            out["mh"][k] = max(out["mh"][k], ouverture)
        if "ml" in out:
            out["ml"][k] = min(out["ml"][k], ouverture)

    def gonfler(c, debut, plus):
        if c in out and debut < m:
            v0 = np.asarray(out[c])
            v = v0.astype(np.float64, copy=True)
            v[debut:] = v[debut:] * rng.uniform(1.5, 3.0, size=m - debut) + plus
            out[c] = v if np.issubdtype(v0.dtype, np.floating) else \
                np.minimum(np.round(v), np.iinfo(v0.dtype).max).astype(v0.dtype)

    gonfler("n", k, 1.0)                                      # le nombre de ticks de la seconde de décision est futur
    gonfler("spread_source", k, 0.0)                          # spread de la source à la clôture de la seconde : futur
    if "symbole" not in out:                                  # marché sans modèle de coûts : colonnes changées à la main
        gonfler("gliss", k, 0.0)                              # le glissement de la seconde de décision contient sa clôture
        gonfler("demi", k + 1, 0.0)
        gonfler("agitation", k + 1, 0.0)
    if retirer > 0 and k + 2 < m:                             # secondes cotées : on en retire une partie après la coupe
        garde = np.ones(m, bool)
        garde[k + 1:] = rng.random(m - k - 1) >= retirer
        for c in COLONNES_CONNUES:
            if c in out and _est_tableau(out[c], m):
                out[c] = np.asarray(out[c])[garde]
    return _rhabiller(out)


def tronquer_apres(marche: dict, t_coupe: int) -> dict:
    """Copie du marché arrêté juste après l'ouverture de la seconde de décision (comme en direct : rien n'existe après)."""
    sec = np.asarray(marche["sec"])
    m = sec.shape[0]
    k = int(np.searchsorted(sec, t_coupe, side="left"))
    out = _copie(marche)
    if k >= m:
        return _rhabiller(out)
    for c in COLONNES_CONNUES:
        if c in out and _est_tableau(out[c], m):
            out[c] = np.array(np.asarray(out[c])[:k + 1], copy=True)
    for c in ("mh", "ml", "mc"):
        if c in out and "mo" in out:
            out[c] = out[c].astype(np.float64, copy=True)
            out[c][k] = float(np.asarray(marche["mo"], dtype=np.float64)[k])
    if "n" in out:
        out["n"][k] = 1
    if "symbole" not in out and "gliss" in out:
        out["gliss"] = out["gliss"].astype(np.float64, copy=True)
        out["gliss"][k] = 2.0 * out["gliss"][k] + 1e-9
    return _rhabiller(out)


# ------------------------------------------------------------------ sortie du générateur : mise en forme, comparaison

def _normaliser(sortie, cle_temps: str):
    """Sortie du générateur (dict, DataFrame, dict de Series ou de listes) -> (temps, colonnes, valeurs seules, refus)."""
    refus: list[str] = []
    if hasattr(sortie, "columns") and hasattr(sortie, "to_dict"):               # DataFrame
        sortie = {str(c): sortie[c].to_numpy() for c in sortie.columns}
    if not isinstance(sortie, dict):
        return None, {}, {}, [f"sortie de type {type(sortie).__name__} : il faut un dictionnaire ou un tableau à colonnes"]
    if cle_temps not in sortie:
        return None, {}, {}, [f"colonne de temps « {cle_temps} » absente de la sortie"]
    t = np.asarray(sortie[cle_temps])
    if t.ndim != 1 or t.dtype.kind not in "iuf":
        return None, {}, {}, [f"colonne de temps « {cle_temps} » : il faut une suite de nombres"]
    n = t.shape[0]
    cols, seules = {}, {}
    for c, v in sortie.items():
        if c == cle_temps:
            continue
        try:
            a = np.asarray(v)
        except Exception:
            refus.append(f"colonne « {c} » : valeur non convertible en tableau")
            continue
        if a.ndim == 0:
            seules[c] = a
        elif a.shape[0] == n:
            cols[c] = a
        else:
            refus.append(f"colonne « {c} » : {a.shape[0]} valeurs pour {n} lignes (non comparable ligne à ligne)")
    return t, cols, seules, refus


def _egal(a: np.ndarray, b: np.ndarray, tolerance: float) -> bool:
    if a.shape != b.shape:
        return False
    if a.dtype.kind in "fc" or b.dtype.kind in "fc":
        try:
            a = a.astype(np.float64)
            b = b.astype(np.float64)
        except (TypeError, ValueError):
            return bool(np.array_equal(a, b))
        nan = np.isnan(a) & np.isnan(b)
        if tolerance > 0:
            return bool(np.all(nan | (np.abs(a - b) <= tolerance * (1.0 + np.abs(a)))))
        return bool(np.all(nan | (a == b)))
    return bool(np.array_equal(a, b))


def _nb_lignes_differentes(a: np.ndarray, b: np.ndarray) -> int:
    if a.shape != b.shape:
        return -1
    try:
        x, y = a.astype(np.float64), b.astype(np.float64)
        dif = ~((x == y) | (np.isnan(x) & np.isnan(y)))
    except (TypeError, ValueError):
        dif = a != b
    return int(np.asarray(dif).reshape(a.shape[0], -1).any(axis=1).sum())


def _comparer(ref, mod, T: int, tolerance: float, essai: str) -> list[dict]:
    """Écarts entre la sortie de référence et la sortie sur marché modifié, sur les lignes datées ≤ T."""
    t0, c0, s0 = ref
    t1, c1, s1, refus = mod
    if refus or t1 is None:
        return [{"coupe": T, "essai": essai, "colonne": "-", "detail": "sortie non comparable : " + " ; ".join(refus)}]
    ecarts = []
    g0, g1 = t0 <= T, t1 <= T
    if int(g0.sum()) != int(g1.sum()) or not np.array_equal(t0[g0], t1[g1]):
        return [{"coupe": T, "essai": essai, "colonne": "temps", "detail": f"{int(g0.sum())} lignes contre {int(g1.sum())}"}]
    for c, a in c0.items():
        if c not in c1:
            ecarts.append({"coupe": T, "essai": essai, "colonne": c, "detail": "colonne absente sur le marché modifié"})
        elif not _egal(a[g0], c1[c][g1], tolerance):
            ecarts.append({"coupe": T, "essai": essai, "colonne": c, "lignes_differentes": _nb_lignes_differentes(a[g0], c1[c][g1])})
    for c, a in s0.items():
        if c not in s1 or not _egal(np.atleast_1d(a), np.atleast_1d(s1[c]), tolerance):
            ecarts.append({"coupe": T, "essai": essai, "colonne": c, "detail": "valeur seule qui change quand le futur change"})
    return ecarts


# ------------------------------------------------------------------ choix des coupes

def _empreinte_sortie(t, cols) -> int:
    h = zlib.crc32(np.ascontiguousarray(t).tobytes())
    for c in sorted(cols):
        try:
            h = zlib.crc32(np.ascontiguousarray(cols[c]).tobytes(), h)
        except Exception:
            h = zlib.crc32(repr(cols[c]).encode(), h)
    return h


def _choisir_coupes(t: np.ndarray, sec: np.ndarray, n_coupes: int, rng, reduit: bool = False) -> dict:
    """`reduit` : fenêtre d'une journée (une seule coupe particulière, une seconde quelconque, une troncature)."""
    tu = np.unique(t[np.isfinite(t)] if t.dtype.kind == "f" else t).astype(np.int64)
    nu = tu.shape[0]
    if nu == 0:                                               # journée sans décision : des secondes quelconques seulement
        return {"decisions": [], "particulieres": [], "troncatures": [],
                "secondes_quelconques": sorted({int(sec[int(i)]) for i in rng.integers(0, sec.shape[0], size=n_coupes + 1)})}
    lo, hi = int(np.ceil(0.02 * (nu - 1))), int(np.floor(0.995 * (nu - 1)))
    bords = np.linspace(lo, hi + 1, n_coupes + 1).astype(np.int64)
    decisions = sorted({int(tu[int(rng.integers(a, max(a + 1, b)))]) for a, b in zip(bords[:-1], bords[1:])})
    # instants particuliers : autour des pauses (première décision après, dernière avant) et débuts d'heure
    n_part = 1 if reduit else max(6, n_coupes // 5)
    pauses = np.where(np.diff(tu) > PAUSE_S)[0]
    candidats = [tu[pauses + 1], tu[pauses], tu[tu % 3600 == 0]]
    particulieres: set[int] = set()
    for cand in candidats:
        cand = cand[(cand >= tu[lo]) & (cand <= tu[hi])]
        if cand.shape[0]:
            particulieres.update(int(x) for x in rng.choice(cand, size=min(cand.shape[0], max(2, n_part // 3)), replace=False))
        if reduit and particulieres:
            particulieres = {sorted(particulieres)[int(rng.integers(len(particulieres)))]}
            break
    particulieres -= set(decisions)
    n_autres = 1 if reduit else max(4, n_coupes // 10)
    s_lo, s_hi = int(0.02 * sec.shape[0]), max(int(0.02 * sec.shape[0]) + 1, int(0.995 * sec.shape[0]))
    secondes = sorted({int(sec[int(i)]) for i in rng.integers(s_lo, s_hi, size=n_autres)})
    troncatures = sorted({int(x) for x in rng.choice(tu[lo:hi + 1], size=min(n_autres, hi + 1 - lo), replace=False)})
    return {"decisions": decisions, "particulieres": sorted(particulieres), "secondes_quelconques": secondes, "troncatures": troncatures}


# ------------------------------------------------------------------ le juge

def _change_apres(ref, mod, T: int, tolerance: float) -> bool | None:
    """La sortie change-t-elle après la coupe ? None si aucune des deux sorties n'a de ligne après la coupe."""
    t0, c0, _ = ref
    t1, c1, _, refus = mod
    if refus or t1 is None:
        return None
    g0, g1 = t0 > T, t1 > T
    if not g0.any() and not g1.any():
        return None
    if int(g0.sum()) != int(g1.sum()) or not np.array_equal(t0[g0], t1[g1]):
        return True
    return any(c not in c1 or not _egal(a[g0], c1[c][g1], tolerance) for c, a in c0.items())


def _essais(appeler, marche: dict, ref, coupes: dict, rng, graine: int, tolerance: float, arret: bool) -> dict:
    """Compare la sortie de référence à celle des marchés modifiés, coupe par coupe."""
    bilan = {"ecarts": [], "essais": 0, "changements": 0, "essais_inverses": 0}

    def essayer(T: int, nom: str, fabrique):
        bilan["essais"] += 1
        try:
            mod = appeler(fabrique())
        except Exception as e:                                # un générateur qui plante quand le futur change dépend du futur
            bilan["ecarts"].append({"coupe": T, "essai": nom, "colonne": "-", "detail": f"plantage : {type(e).__name__} : {e}"[:300]})
            return
        bilan["ecarts"].extend(_comparer(ref, mod, T, tolerance, nom))
        change = None if nom == "troncature" else _change_apres(ref, mod, T, tolerance)
        if change is not None:
            bilan["essais_inverses"] += 1
            bilan["changements"] += int(change)

    # ordre des essais : les troncatures et les coupes particulières d'abord, puis les coupes ordinaires mélangées
    plan = [(T, "troncature", 0) for T in coupes["troncatures"]]
    plan += [(T, "saut", sg) for T in coupes["particulieres"] for sg in (1, -1)]
    ordinaires = [(T, "saut", sg) for T in coupes["decisions"] for sg in (1, -1)]
    plan += [ordinaires[i] for i in rng.permutation(len(ordinaires))]
    plan += [(T, "seconde quelconque", 0) for T in coupes["secondes_quelconques"]]
    for T, genre, sg in plan:
        if arret and bilan["ecarts"]:
            break
        if genre == "troncature":
            essayer(T, "troncature", lambda T=T: tronquer_apres(marche, T))
        elif genre == "saut":
            essayer(T, "saut vers le haut" if sg > 0 else "saut vers le bas", lambda T=T, sg=sg: perturber_apres(marche, T, graine, sg))
        else:
            essayer(T, "seconde quelconque", lambda T=T: perturber_apres(marche, T, graine, 0))
    return bilan


def _refus_inverse(changements: int, essais: int) -> str | None:
    if essais < ESSAIS_INVERSES_MIN:
        return f"trop peu d'essais avec une sortie après la coupe ({essais}) pour savoir si le générateur lit le marché donné"
    if changements < PART_CHANGE_MIN * essais:
        return (f"le générateur ne lit pas le marché donné : sa sortie après la coupe ne change que dans {changements} essais sur "
                f"{essais} (mémoire, fichier, ou décisions qui ne dépendent pas des prix)")
    return None


def _rapport_vide() -> dict:
    return {"causal": False, "n_coupes": 0, "essais": 0, "n_lignes": 0, "colonnes_comparees": [], "ecarts": [],
            "methode": "données modifiées après l'instant de coupe (prix dans les deux sens, ticks, secondes cotées, "
                       "coûts recalculés) et marché tronqué ; les lignes datées avant ou à la coupe doivent rester identiques, "
                       "celles d'après doivent changer",
            "limites": LIMITES}


def verifier(generateur, marche: dict, cle_temps: str = "t_dec", n_coupes: int = 50, graine: int = GRAINE,
             tolerance: float = 0.0, arret_au_premier_ecart: bool = False) -> dict:
    """Vérifie que `generateur(marche)` lit le marché donné et ne lit pas le futur.

    Le générateur rend un dictionnaire de colonnes alignées (tableaux numpy, listes, Series) ou un DataFrame, avec la
    colonne de temps `cle_temps` ; toute valeur seule (nombre, texte) doit rester la même quel que soit le futur.
    Rend un rapport dont le champ « causal » ne vaut True que si toutes les comparaisons sont identiques avant la coupe
    et que la sortie change après elle.
    `arret_au_premier_ecart` : s'arrêter dès qu'une lecture du futur est prouvée (le verdict est le même, plus vite)."""
    base_rapport = _rapport_vide()
    inconnues = cles_refusees(marche)
    if inconnues:
        return base_rapport | {"raison": "marché refusé : clés que le test ne sait pas modifier : " + ", ".join(inconnues)}
    with lectures_fermees() as tentatives:
        def appeler(m: dict):
            return _normaliser(generateur(m), cle_temps)

        def relecture() -> dict:
            return base_rapport | {"raison": f"le générateur relit les données au lieu du marché donné : {tentatives[0]}"}

        try:
            t, cols, seules, refus = appeler(_rhabiller(_copie(marche)))      # mêmes coûts recalculés que sur les marchés modifiés
        except Exception as e:
            return relecture() if tentatives else base_rapport | {"raison": f"le générateur plante : {type(e).__name__} : {e}"[:400]}
        if tentatives:
            return relecture()
        if refus or t is None:
            return base_rapport | {"raison": "sortie non comparable : " + " ; ".join(refus)}
        if t.shape[0] < 20:
            return base_rapport | {"raison": "trop peu de lignes pour juger (moins de 20)", "n_lignes": int(t.shape[0])}
        if not cols:
            return base_rapport | {"raison": "aucune colonne autre que le temps à comparer : impossible de conclure",
                                   "n_lignes": int(t.shape[0])}
        rng = np.random.default_rng([int(graine) % (2 ** 32), _empreinte_sortie(t, cols)])
        coupes = _choisir_coupes(t, np.asarray(marche["sec"]), int(n_coupes), rng)
        b = _essais(appeler, marche, (t, cols, seules), coupes, rng, graine, tolerance, arret_au_premier_ecart)
        if tentatives:
            return relecture()
    ecarts = b["ecarts"]
    raison = None if ecarts else _refus_inverse(b["changements"], b["essais_inverses"])
    r = base_rapport | {
        "causal": not ecarts and raison is None, "n_coupes": int(sum(len(v) for v in coupes.values())), "essais": b["essais"],
        "detail_coupes": {k: len(v) for k, v in coupes.items()}, "n_lignes": int(t.shape[0]),
        "colonnes_comparees": sorted(cols), "valeurs_seules_comparees": sorted(seules),
        "controle_inverse": {"changements": b["changements"], "essais": b["essais_inverses"]},
        "n_ecarts": len(ecarts), "ecarts": ecarts[:50]}
    return r | ({"raison": raison} if raison else {})


# ------------------------------------------------------------------ le champion

def _iso(jour: int) -> str:
    return (_dt.date(1970, 1, 1) + _dt.timedelta(days=int(jour))).isoformat()


def _choisir_fenetres(jours: np.ndarray, table, periode, rng) -> list[int]:
    """Une journée par tranche de la période, plus les journées les plus gagnantes du champion."""
    from outils import score
    tranches = np.array_split(jours, min(N_FENETRES, jours.shape[0]))
    choix = {int(x[int(rng.integers(x.shape[0]))]) for x in tranches}
    j, g, _ = score.gains_du_jour(table, periode)
    for k in np.argsort(-g, kind="stable")[:N_MEILLEURES]:
        if g[k] > 0 and j[k] in jours:
            choix.add(int(j[k]))
    return sorted(choix)


def _colonne(sortie, nom: str, n: int, typ) -> np.ndarray | None:
    t, cols, seules, _ = sortie
    v = cols.get(nom, seules.get(nom))
    return None if v is None else np.broadcast_to(np.asarray(v), (n,)).astype(typ)


def _decisions_prises(m: dict, symbole: str, sortie, regles: dict, taille_constante: float | None) -> tuple[dict, bool]:
    """Décisions du générateur gardées par les règles d'admission et de portefeuille du laboratoire.
    Rend (colonnes, « la taille vient du générateur »)."""
    from labo import marche as _marche, moteur
    from outils.temps import jour_de_seance
    t = sortie[0]
    if not np.array_equal(t, np.floor(t)):
        raise ValueError("instants de décision non entiers")
    n = t.shape[0]
    o = {"t_dec": t.astype(np.int64)} | {c: _colonne(sortie, c, n, typ) for c, typ in
                                         (("sens", np.int64), ("tp", np.float64), ("sl", np.float64), ("duree_max", np.int64))}
    manque = [c for c, v in o.items() if v is None]
    if manque:
        raise ValueError(f"la sortie du générateur n'a pas les colonnes {manque}")
    fraction = _colonne(sortie, "fraction", n, np.float64)
    donnee = fraction is not None
    if not donnee:
        if taille_constante is None:
            raise ValueError("la taille des ordres du champion varie, mais le générateur ne donne pas la colonne « fraction »")
        fraction = np.full(n, taille_constante)
    o["fraction"] = fraction
    ordre = np.argsort(o["t_dec"], kind="stable")
    o = {c: v[ordre] for c, v in o.items()}
    if n == 0:
        return o, donnee
    lim = _marche.limites(m, o["t_dec"], symbole)
    ok = lim["admis"](o["duree_max"])
    o["t_limite"] = lim["t_limite"]
    o = {c: v[ok] for c, v in o.items()}
    r = moteur.simuler(m, o, **_marche.parametres_moteur())
    pris = moteur.portefeuille(r, o, jour_de_seance(o["t_dec"]), fraction=o["fraction"], **regles)
    return {c: v[pris] for c, v in o.items()}, donnee


def _ecart_des_decisions(champion: dict, generateur: dict, avec_taille: bool) -> str | None:
    """Mêmes décisions (instant, sens, objectif, stop, durée [, taille]) ? Rend la première différence en clair."""
    def ranger(o):
        i = np.lexsort((o["duree_max"], o["sl"], o["tp"], o["sens"], o["t_dec"]))
        return {c: v[i] for c, v in o.items()}

    a, b = ranger(champion), ranger(generateur)
    ca = {(int(t), int(s)) for t, s in zip(a["t_dec"], a["sens"])}
    cb = {(int(t), int(s)) for t, s in zip(b["t_dec"], b["sens"])}
    if ca - cb:
        return f"{len(ca - cb)} ordres du champion sur {len(ca)} n'ont pas leur décision dans la sortie du générateur"
    if cb - ca:
        return (f"{len(cb - ca)} décisions du générateur ne sont pas dans la liste du champion, alors que les règles d'admission et de "
                "portefeuille les gardent")
    if a["t_dec"].shape[0] != b["t_dec"].shape[0]:
        return f"{a['t_dec'].shape[0]} ordres du champion pour {b['t_dec'].shape[0]} décisions du générateur"
    if not np.array_equal(a["duree_max"], b["duree_max"]):
        return "durée maximale différente"
    for c in ("tp", "sl") + (("fraction",) if avec_taille else ()):
        if not np.all(np.abs(a[c] - b[c]) <= TOLERANCE_DECISION * np.abs(b[c])):
            return f"« {c} » différent sur {int((np.abs(a[c] - b[c]) > TOLERANCE_DECISION * np.abs(b[c])).sum())} ordres"
    return None


def _renseignements(generateur) -> tuple[int, dict]:
    import inspect
    from labo import moteur
    elan = getattr(generateur, "elan_jours", 0)
    if isinstance(elan, bool) or not isinstance(elan, (int, np.integer)) or not 0 <= elan <= ELAN_MAX:
        raise ValueError(f"elan_jours : un entier de 0 à {ELAN_MAX} est attendu ({elan!r})")
    regles = getattr(generateur, "portefeuille", {"max_positions": 1})
    connues = set(inspect.signature(moteur.portefeuille).parameters) - {"res", "ordres", "jour", "fraction"}
    if not isinstance(regles, dict) or not set(regles) <= connues:
        raise ValueError(f"portefeuille : règles connues : {sorted(connues)}")
    return int(elan), dict(regles)


def _marches_de_la_journee(symbole: str, jour: int, elan: int, periodes, scenario: str, regard):
    """Marché de l'élan et de la journée ; puis, pour les premières journées d'une période, le même sans ce qui précède
    la période (le laboratoire a pu lancer ses moyennes au début de la période)."""
    from labo import marche as _marche
    from outils import score
    avant = score._ouvrables(jour - 2 * elan - 15, jour)
    a = _iso((int(avant[-elan]) if elan else jour) - 1)
    deb, fin = next(((x, y) for x, y in periodes if x <= _iso(jour) < y))
    b = min(_iso(jour + 1), fin)
    for debut in ([a] if a >= deb else [a, deb]):
        yield _marche.charger(symbole, debut, b, scenario=scenario, motif="causalité du champion", regard_controle=regard, mois_absents="tolerer")


def _une_fenetre(generateur, m: dict, symbole: str, jour: int, champion: dict, regles: dict, taille: float | None,
                 n_coupes: int, graine: int) -> dict:
    """Une journée : mêmes décisions que le champion, puis coupes. Le premier appel se fait sur un marché tout faux."""
    from outils.temps import debut_journee
    d, f = int(debut_journee([jour])[0]), int(debut_journee([jour + 1])[0])
    r = {"jour": _iso(jour), "ordres_du_champion": int(champion["t_dec"].shape[0]), "n_coupes": 0, "essais": 0, "changements": 0,
         "essais_inverses": 0, "n_lignes": 0, "ecarts": [], "raison": None}

    def appeler(x: dict):
        s = _normaliser(generateur(x), "t_dec")
        if s[0] is None or s[3]:
            raise ValueError("sortie du générateur illisible : " + " ; ".join(s[3]))
        return s

    refusees = cles_refusees(m)
    if refusees or m["sec"].shape[0] == 0:
        return r | {"raison": f"marché de la journée illisible {refusees}"}
    t0 = int(m["sec"][0]) - 1
    try:
        faux = appeler(perturber_apres(m, t0, graine, 1))
        vrai = appeler(_copie(m))
        prises, avec_taille = _decisions_prises(m, symbole, vrai, regles, taille)
        g = (prises["t_dec"] >= d) & (prises["t_dec"] < f)
        ecart = _ecart_des_decisions(champion, {c: v[g] for c, v in prises.items()}, avec_taille)
        if ecart:
            return r | {"raison": ecart}
        t, cols, seules, _ = appeler(_rhabiller(_copie(m)))
    except Exception as e:
        return r | {"raison": f"{type(e).__name__} : {e}"[:400]}
    ref = (t, cols, seules)
    change = _change_apres(ref, faux, t0, 0.0)
    sec = m["sec"][(m["sec"] >= d) & (m["sec"] < f)]
    rng = np.random.default_rng([graine % (2 ** 32), _empreinte_sortie(t, cols), jour])
    coupes = _choisir_coupes(t[(t >= d) & (t < f)], sec, n_coupes, rng, reduit=True)
    b = _essais(appeler, m, ref, coupes, rng, graine, 0.0, True)
    return r | {"n_coupes": int(sum(len(v) for v in coupes.values())), "essais": b["essais"], "ecarts": b["ecarts"],
                "changements": b["changements"] + int(change is True), "essais_inverses": b["essais_inverses"] + int(change is not None),
                "n_lignes": int(((t >= d) & (t < f)).sum())}


def juger_champion(generateur, symbole: str, periode, ordres: dict, fraction: np.ndarray, table, *, n_coupes: int = COUPES_MIN,
                   scenario: str = "base", regard_controle: tuple | None = None) -> dict:
    """Le générateur est-il celui du champion, et ne lit-il pas le futur ? S'arrête à la première preuve du contraire."""
    from outils import score, temoin
    from outils.temps import jour_de_seance
    periodes = temoin._periodes(periode)
    per = periodes if len(periodes) > 1 else periodes[0]
    n_coupes = max(COUPES_MIN, int(n_coupes))
    elan, regles = _renseignements(generateur)
    res = _rapport_vide() | {"elan_jours": elan, "portefeuille": regles, "n_coupes_demandees": n_coupes, "graine": GRAINE, "fenetres": [],
                            "memes_decisions_que_le_champion": False}
    refus, jours = temoin.lier(symbole, periodes, {"champion": (ordres, fraction, table)}, scenario=scenario, motif="causalité du champion",
                               regard_controle=regard_controle)
    if refus["champion"]:
        return res | {"raison": refus["champion"]}
    jours = jours[np.isin(jours, score.journees(per))]
    if jours.shape[0] == 0:
        return res | {"raison": "aucune journée cotée dans la période"}
    taille = float(fraction[0]) if np.ptp(fraction) <= 1e-9 * abs(float(fraction[0])) else None
    jd = jour_de_seance(ordres["t_dec"])
    rng = np.random.default_rng([GRAINE, zlib.crc32(np.ascontiguousarray(ordres["t_dec"]).tobytes())])
    fenetres = _choisir_fenetres(jours, table, per, rng)
    par_fenetre = -(-n_coupes // len(fenetres))
    total = {"n_coupes": 0, "essais": 0, "changements": 0, "essais_inverses": 0, "n_lignes": 0}
    raison, ecarts = None, []
    for j in fenetres:
        du_jour = {c: v[jd == j] for c, v in (ordres | {"fraction": fraction}).items()}
        for m in _marches_de_la_journee(symbole, j, elan, periodes, scenario, regard_controle):
            with lectures_fermees() as tentatives:
                r = _une_fenetre(generateur, m, symbole, j, du_jour, regles, taille, par_fenetre, GRAINE)
            if tentatives:
                r["raison"] = f"le générateur relit les données au lieu du marché donné : {tentatives[0]}"
            if r["raison"] is None or tentatives:
                break
        res["fenetres"].append({k: r[k] for k in ("jour", "ordres_du_champion", "n_coupes", "essais", "raison")})
        for k in total:
            total[k] += r[k]
        ecarts = r["ecarts"]
        if r["raison"] or ecarts:
            raison = f"journée du {r['jour']} : {r['raison']}" if r["raison"] else None
            break
    if not raison and not ecarts:
        raison = _refus_inverse(total["changements"], total["essais_inverses"])
        if raison is None and total["n_coupes"] < COUPES_MIN:
            raison = f"{total['n_coupes']} coupes seulement (minimum {COUPES_MIN})"
    res |= {"n_coupes": total["n_coupes"], "essais": total["essais"], "n_lignes": total["n_lignes"], "ecarts": ecarts[:50],
            "n_ecarts": len(ecarts), "controle_inverse": {"changements": total["changements"], "essais": total["essais_inverses"]},
            "memes_decisions_que_le_champion": not (raison or "").startswith("journée du"),
            "causal": raison is None and not ecarts}
    return res | ({"raison": raison} if raison else {})


def juger_fichiers(generateur: str, symbole: str, periode, decisions: Path, table: Path, n_coupes: int = COUPES_MIN,
                   regard_controle: tuple | None = None, scenario: str = "base") -> dict:
    """Relance le jugement depuis les fichiers. Déterministe ; tout ce qu'il faut pour le refaire est dans le rapport.
    `generateur` : « module:fonction ». Une entrée illisible donne un refus avec sa raison, jamais une erreur."""
    res = _rapport_vide() | {"juge": "outils/causalite.py", "generateur": generateur, "symbole": symbole, "scenario": scenario,
                            "memes_decisions_que_le_champion": False}
    try:
        import importlib
        import inspect
        from outils import rejouer_ticks, score, temoin

        def sha(chemin) -> str:
            return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()

        res |= {"periode": [list(x) for x in temoin._periodes(periode)], "sha256_decisions": sha(decisions), "sha256_champion": sha(table)}
        nom_module, _, nom_fonction = str(generateur).partition(":")
        with lectures_fermees():
            module = importlib.import_module(nom_module)
        f = getattr(module, nom_fonction)
        res |= {"sha256_module": sha(inspect.getsourcefile(module)),
                "sha256_fichiers": {str(x): sha(RACINE / x) for x in getattr(f, "fichiers", [])}}
        ordres, fraction = rejouer_ticks.lire_decisions(Path(decisions))
        return res | juger_champion(f, symbole, periode, ordres, fraction, score.lire_table(table), n_coupes=n_coupes,
                                    scenario=scenario, regard_controle=regard_controle)
    except Exception as e:                                    # pièce absente, illisible ou lecture refusée : refus écrit
        return res | {"raison": f"entrée refusée : {type(e).__name__} : {e}"[:500]}


def main() -> int:
    import argparse
    from outils import empreintes, score
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--generateur", required=True, help="module:fonction, ex. labo.strategie.champion:decisions")
    p.add_argument("--symbole", required=True)
    p.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=(None, None), help="période du champion")
    p.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    p.add_argument("--decisions", required=True, help="fichier .npz des décisions prises par le champion")
    p.add_argument("--champion", required=True, help="liste d'ordres du champion")
    p.add_argument("--etape", type=int, required=True)
    p.add_argument("--coupes", type=int, default=COUPES_MIN)
    p.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    r = juger_fichiers(a.generateur, a.symbole, score.lire_periode(a.periode[0], a.periode[1], a.periodes), Path(a.decisions), Path(a.champion),
                       a.coupes, (a.etape, a.regard_controle) if a.regard_controle else None)
    r.update({"etape": a.etape, "empreinte_juges": empreintes.empreinte_globale()})
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(r, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print("CAUSAL" if r["causal"] else "REFUSÉ", json.dumps({k: r.get(k) for k in ("n_coupes", "n_lignes", "raison")}, ensure_ascii=False), r["ecarts"][:3])
    return 0 if r["causal"] else 1


if __name__ == "__main__":
    # la commande doit partager ses fonctions avec les modules qui importent outils.causalite (même verrou des lectures)
    from outils import causalite
    sys.exit(causalite.main())
