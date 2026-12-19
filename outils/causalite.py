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

Ce que ce test NE VOIT PAS : une information du futur rangée d'avance (modèle entraîné sur toute la période, table
préparée, cache, fichier). Ce risque est porté par le protocole de marche en avant (entraînement toujours avant le
test) et, à l'étape 9, par la comparaison ligne à ligne entre les décisions du laboratoire et celles de l'EA.
Une triche qui ne touche qu'une petite part p des décisions échappe à N coupes avec une probabilité (1 − p)^N :
avec 50 coupes, 0,5 % pour p = 10 %, 8 % pour p = 5 % ; augmenter `n_coupes` pour un contrôle plus fin.

    from outils import causalite
    rapport = causalite.verifier(generateur, marche)       # rapport["causal"] doit être True

    python outils/causalite.py --generateur labo.strategie.champion:decisions --symbole USTEC \
           --periode 2024-03-01 2024-05-01 --sortie rapports/etape4/causalite.json [--champion table.parquet] [--coupes 50]
    (le générateur est une fonction `f(marche) -> colonnes` avec la colonne de temps « t_dec »)
"""
from __future__ import annotations

import zlib

import numpy as np

GRAINE = 20261218
COLONNES_PRIX = ("mo", "mh", "ml", "mc")
COLONNES_BRUTES = ("sec", "mo", "mh", "ml", "mc", "n", "spread_source")
COLONNES_DERIVEES = ("agitation", "demi", "gliss")
COLONNES_CONNUES = COLONNES_BRUTES + COLONNES_DERIVEES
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


def colonnes_inconnues(marche: dict) -> list[str]:
    """Colonnes alignées sur les secondes que le test ne sait pas modifier (donc qu'il refuse)."""
    m = len(marche["sec"])
    return sorted(c for c, v in marche.items() if c not in COLONNES_CONNUES and m > 0 and _est_tableau(v, m))


def _copie(marche: dict) -> dict:
    return {c: (np.array(v, copy=True) if isinstance(v, np.ndarray) else v) for c, v in marche.items()}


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


def _choisir_coupes(t: np.ndarray, sec: np.ndarray, n_coupes: int, rng) -> dict:
    tu = np.unique(t[np.isfinite(t)] if t.dtype.kind == "f" else t).astype(np.int64)
    nu = tu.shape[0]
    lo, hi = int(np.ceil(0.02 * (nu - 1))), int(np.floor(0.995 * (nu - 1)))
    bords = np.linspace(lo, hi + 1, n_coupes + 1).astype(np.int64)
    decisions = sorted({int(tu[int(rng.integers(a, max(a + 1, b)))]) for a, b in zip(bords[:-1], bords[1:])})
    # instants particuliers : autour des pauses (première décision après, dernière avant) et débuts d'heure
    n_part = max(6, n_coupes // 5)
    pauses = np.where(np.diff(tu) > PAUSE_S)[0]
    candidats = [tu[pauses + 1], tu[pauses], tu[tu % 3600 == 0]]
    particulieres: set[int] = set()
    for cand in candidats:
        cand = cand[(cand >= tu[lo]) & (cand <= tu[hi])]
        if cand.shape[0]:
            particulieres.update(int(x) for x in rng.choice(cand, size=min(cand.shape[0], max(2, n_part // 3)), replace=False))
    particulieres -= set(decisions)
    n_autres = max(4, n_coupes // 10)
    s_lo, s_hi = int(0.02 * sec.shape[0]), max(int(0.02 * sec.shape[0]) + 1, int(0.995 * sec.shape[0]))
    secondes = sorted({int(sec[int(i)]) for i in rng.integers(s_lo, s_hi, size=n_autres)})
    troncatures = sorted({int(x) for x in rng.choice(tu[lo:hi + 1], size=min(n_autres, hi + 1 - lo), replace=False)})
    return {"decisions": decisions, "particulieres": sorted(particulieres), "secondes_quelconques": secondes, "troncatures": troncatures}


# ------------------------------------------------------------------ le juge

def verifier(generateur, marche: dict, cle_temps: str = "t_dec", n_coupes: int = 50, graine: int = GRAINE,
             tolerance: float = 0.0, arret_au_premier_ecart: bool = False) -> dict:
    """Vérifie que `generateur(marche)` ne lit pas le futur.

    Le générateur rend un dictionnaire de colonnes alignées (tableaux numpy, listes, Series) ou un DataFrame, avec la
    colonne de temps `cle_temps` ; toute valeur seule (nombre, texte) doit rester la même quel que soit le futur.
    Rend un rapport dont le champ « causal » ne vaut True que si toutes les comparaisons sont identiques.
    `arret_au_premier_ecart` : s'arrêter dès qu'une lecture du futur est prouvée (le verdict est le même, plus vite)."""
    base_rapport = {"causal": False, "n_coupes": 0, "essais": 0, "n_lignes": 0, "colonnes_comparees": [], "ecarts": [],
                    "methode": "données modifiées après l'instant de coupe (prix dans les deux sens, ticks, secondes cotées, "
                               "coûts recalculés) et marché tronqué ; les lignes datées avant ou à la coupe doivent rester identiques",
                    "limites": LIMITES}
    inconnues = colonnes_inconnues(marche)
    if inconnues:
        return base_rapport | {"raison": "marché refusé : colonnes que le test ne sait pas modifier : " + ", ".join(inconnues)}
    base = _rhabiller(_copie(marche))                         # mêmes coûts recalculés que sur les marchés modifiés
    t, cols, seules, refus = _normaliser(generateur(base), cle_temps)
    if refus or t is None:
        return base_rapport | {"raison": "sortie non comparable : " + " ; ".join(refus)}
    if t.shape[0] < 20:
        return base_rapport | {"raison": "trop peu de lignes pour juger (moins de 20)", "n_lignes": int(t.shape[0])}
    if not cols:
        return base_rapport | {"raison": "aucune colonne autre que le temps à comparer : impossible de conclure",
                               "n_lignes": int(t.shape[0])}
    sec = np.asarray(marche["sec"])
    rng = np.random.default_rng([int(graine) % (2 ** 32), _empreinte_sortie(t, cols)])
    coupes = _choisir_coupes(t, sec, int(n_coupes), rng)
    ref = (t, cols, seules)
    ecarts: list[dict] = []
    essais = 0

    def essayer(T: int, nom: str, fabrique):
        nonlocal essais
        essais += 1
        try:
            mod = _normaliser(generateur(fabrique()), cle_temps)
        except Exception as e:                                # un générateur qui plante quand le futur change dépend du futur
            ecarts.append({"coupe": T, "essai": nom, "colonne": "-", "detail": f"plantage : {type(e).__name__} : {e}"[:300]})
            return
        ecarts.extend(_comparer(ref, mod, T, tolerance, nom))

    # ordre des essais : les troncatures et les coupes particulières d'abord, puis les coupes ordinaires mélangées
    plan = [(T, "troncature", 0) for T in coupes["troncatures"]]
    plan += [(T, "saut", sg) for T in coupes["particulieres"] for sg in (1, -1)]
    ordinaires = [(T, "saut", sg) for T in coupes["decisions"] for sg in (1, -1)]
    plan += [ordinaires[i] for i in rng.permutation(len(ordinaires))]
    plan += [(T, "seconde quelconque", 0) for T in coupes["secondes_quelconques"]]
    for T, genre, sg in plan:
        if arret_au_premier_ecart and ecarts:
            break
        if genre == "troncature":
            essayer(T, "troncature", lambda T=T: tronquer_apres(marche, T))
        elif genre == "saut":
            essayer(T, "saut vers le haut" if sg > 0 else "saut vers le bas", lambda T=T, sg=sg: perturber_apres(marche, T, graine, sg))
        else:
            essayer(T, "seconde quelconque", lambda T=T: perturber_apres(marche, T, graine, 0))
    return base_rapport | {
        "causal": len(ecarts) == 0, "n_coupes": int(sum(len(v) for v in coupes.values())), "essais": int(essais),
        "detail_coupes": {k: len(v) for k, v in coupes.items()}, "n_lignes": int(t.shape[0]),
        "colonnes_comparees": sorted(cols), "valeurs_seules_comparees": sorted(seules),
        "n_ecarts": len(ecarts), "ecarts": ecarts[:50]}


def main() -> int:
    import argparse
    import hashlib
    import importlib
    import inspect
    import json
    import sys
    from pathlib import Path
    racine = Path(__file__).resolve().parents[1]
    if str(racine) not in sys.path:
        sys.path.insert(0, str(racine))
    from labo import marche as _marche
    from outils import empreintes
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--generateur", required=True, help="module:fonction, la fonction qui transforme le marché en décisions")
    p.add_argument("--symbole", required=True)
    p.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), required=True)
    p.add_argument("--cle-temps", default="t_dec")
    p.add_argument("--coupes", type=int, default=50)
    p.add_argument("--champion", default=None, help="liste d'ordres du champion (son empreinte est notée dans le rapport)")
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    nom_module, _, nom_fonction = a.generateur.partition(":")
    module = importlib.import_module(nom_module)
    generateur = getattr(module, nom_fonction)
    m = _marche.charger(a.symbole, a.periode[0], a.periode[1], motif="test de causalité")
    r = verifier(generateur, m, cle_temps=a.cle_temps, n_coupes=a.coupes)
    r.update({"juge": "outils/causalite.py", "generateur": a.generateur, "symbole": a.symbole, "periode": list(a.periode),
              "sha256_module": hashlib.sha256(Path(inspect.getsourcefile(module)).read_bytes()).hexdigest(),
              "sha256_champion": hashlib.sha256(Path(a.champion).read_bytes()).hexdigest() if a.champion else None,
              "empreinte_juges": empreintes.empreinte_globale()})
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(r, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print("CAUSAL" if r["causal"] else "LIT LE FUTUR", json.dumps({k: r[k] for k in ("n_coupes", "n_lignes")}), r["ecarts"][:3])
    return 0 if r["causal"] else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
