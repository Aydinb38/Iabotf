"""JUGE — moteur de référence, exact au tick (plus lent) : sert à vérifier le moteur S1, à rejouer les champions et
à comparer avec le testeur MT5.

Règles (identiques à celles du testeur MT5 en mode « chaque tick basé sur des ticks réels » avec délai d'exécution) :
  * décision au premier tick de la minute ; prix de référence = cotation de ce tick ;
  * l'ordre au marché est exécuté à la cotation en vigueur `latence_ms` après le tick de décision
    (dernier tick dont l'heure est <= instant de décision + latence) ;
  * stop : premier tick où le bid (achat) est au niveau du stop ou au-delà, exécuté au prix de ce tick ;
  * objectif : premier tick où le bid (achat) dépasse strictement l'objectif, exécuté au prix de l'objectif ;
  * échéance : décision de sortie au premier tick à partir de l'échéance, exécution `latence_ms` plus tard ;
  * un ordre dont l'objectif ou le stop est déjà atteint à l'exécution est refusé (comme le fait le serveur) ;
  * touche exacte : marge de 1e-9 point du côté prudent (stop touché exactement = déclenché ; objectif touché
    exactement = non exécuté), comme dans labo/moteur.py.
"""
from __future__ import annotations

import numpy as np
from numba import njit

EPS = 1e-9          # même marge que labo/moteur.py


@njit(cache=True)
def _simuler_ticks(t, mid, demi, t_dec, sens, tp, sl, duree_max, t_limite, latence_ms, dist_min):
    n = t_dec.shape[0]
    m = t.shape[0]
    etat = np.zeros(n, np.int8)
    t_e = np.zeros(n, np.int64)
    p_e = np.zeros(n, np.float64)
    t_s = np.zeros(n, np.int64)
    p_s = np.zeros(n, np.float64)
    p_ref = np.zeros(n, np.float64)
    for k in range(n):
        td = t_dec[k] * 1000
        lo = 0
        hi = m
        while lo < hi:
            c = (lo + hi) // 2
            if t[c] < td:
                lo = c + 1
            else:
                hi = c
        i0 = lo
        if i0 >= m or t[i0] >= td + 60000:
            continue
        if tp[k] < dist_min or sl[k] < dist_min:
            continue
        s = sens[k]
        ref = mid[i0] + s * demi[i0]
        niv_tp = ref + s * tp[k]
        niv_sl = ref - s * sl[k]
        # exécution : cotation en vigueur à t[i0] + latence
        cible = t[i0] + latence_ms
        ie = i0
        while ie + 1 < m and t[ie + 1] <= cible:
            ie += 1
        px = mid[ie] + s * demi[ie]
        cote = mid[ie] - s * demi[ie]
        if s > 0:
            if cote >= niv_tp - dist_min - EPS or cote <= niv_sl + dist_min + EPS:
                continue
        else:
            if cote <= niv_tp + dist_min + EPS or cote >= niv_sl - dist_min - EPS:
                continue
        p_ref[k] = ref
        p_e[k] = px
        t_e[k] = cible
        t_fin = t_limite[k] * 1000
        code_fin = 5
        if duree_max[k] > 0 and td + duree_max[k] * 1000 < t_fin:
            t_fin = td + duree_max[k] * 1000
            code_fin = 4
        j = ie + 1
        fini = False
        while j < m:
            if t[j] >= t_fin:
                # décision de sortie à ce tick ; exécution à la cotation en vigueur après la latence,
                # le stop et l'objectif restant actifs entre-temps
                cible_s = t[j] + latence_ms
                jj = j
                while True:
                    c2 = mid[jj] - s * demi[jj]
                    if s > 0:
                        if c2 <= niv_sl + EPS:
                            p_s[k] = c2
                            t_s[k] = t[jj]
                            etat[k] = 2
                            fini = True
                            break
                        if c2 > niv_tp + EPS:
                            p_s[k] = niv_tp
                            t_s[k] = t[jj]
                            etat[k] = 1
                            fini = True
                            break
                    else:
                        if c2 >= niv_sl - EPS:
                            p_s[k] = c2
                            t_s[k] = t[jj]
                            etat[k] = 2
                            fini = True
                            break
                        if c2 < niv_tp - EPS:
                            p_s[k] = niv_tp
                            t_s[k] = t[jj]
                            etat[k] = 1
                            fini = True
                            break
                    if jj + 1 < m and t[jj + 1] <= cible_s:
                        jj += 1
                    else:
                        break
                if not fini:
                    p_s[k] = mid[jj] - s * demi[jj]
                    t_s[k] = cible_s
                    etat[k] = code_fin
                    fini = True
                break
            c2 = mid[j] - s * demi[j]
            if s > 0:
                if c2 <= niv_sl + EPS:
                    p_s[k] = c2
                    t_s[k] = t[j]
                    etat[k] = 2
                    fini = True
                    break
                if c2 > niv_tp + EPS:
                    p_s[k] = niv_tp
                    t_s[k] = t[j]
                    etat[k] = 1
                    fini = True
                    break
            else:
                if c2 >= niv_sl - EPS:
                    p_s[k] = c2
                    t_s[k] = t[j]
                    etat[k] = 2
                    fini = True
                    break
                if c2 < niv_tp - EPS:
                    p_s[k] = niv_tp
                    t_s[k] = t[j]
                    etat[k] = 1
                    fini = True
                    break
            j += 1
        if not fini:
            # fin des données : position valorisée à la dernière cotation (jamais une sortie datée avant l'entrée)
            p_s[k] = mid[m - 1] - s * demi[m - 1]
            t_s[k] = t[m - 1] if t[m - 1] > t_e[k] else t_e[k]
            etat[k] = 6
    return etat, t_e, p_e, t_s, p_s, p_ref


SANS_LIMITE = np.iinfo(np.int64).max // 4000      # plus grande heure limite (secondes) représentable en millisecondes


def heures_limites(ordres: dict, n: int, sans_limite: bool, infini: int) -> np.ndarray:
    """Heure limite de chacun des `n` ordres (secondes Unix). La même règle pour les deux moteurs (labo/moteur.py l'importe) :
    colonne absente ou None, heure vide (None, NaN) ou infinie : refus. Avec `sans_limite=True`, ces ordres reçoivent `infini`.
    Une heure finie trop grande pour un entier (1e300) est toujours refusée."""
    v = ordres.get("t_limite")
    if v is None:
        if not sans_limite:
            raise KeyError("ordres sans « t_limite » (fin de séance) : la donner, ou passer sans_limite=True en connaissance de cause")
        return np.full(n, infini, dtype=np.int64)
    v = np.broadcast_to(np.asarray(v), (n,))
    if v.dtype.kind in "iu":
        return np.ascontiguousarray(v, dtype=np.int64)
    x = np.asarray(v, dtype=np.float64)
    vides = ~np.isfinite(x)
    if vides.any() and not sans_limite:
        raise ValueError(f"« t_limite » vide ou infinie pour {int(vides.sum())} ordres : donner l'heure de fin de séance, ou passer sans_limite=True")
    if (np.abs(x[~vides]) > 2.0 ** 62).any():
        raise ValueError("« t_limite » hors de portée : ce n'est pas une heure en secondes Unix")
    res = np.full(n, infini, dtype=np.int64)
    res[~vides] = x[~vides].astype(np.int64)
    return res


def exiger_finis(colonnes: dict, quoi: str) -> None:
    """Refuse des colonnes qui ont une valeur vide ou infinie. Une somme finie prouve que toutes les valeurs le sont, et se calcule
    vite, sans copie ; une somme qui déborde renvoie à la lecture valeur par valeur. Une colonne d'entiers n'a rien à vérifier."""
    for nom, x in colonnes.items():
        x = np.asarray(x)
        if x.dtype.kind in "iub":
            continue
        x = x if x.dtype.kind == "f" else x.astype(np.float64)
        with np.errstate(over="ignore", invalid="ignore"):
            fini = np.isfinite(x.sum()) or bool(np.isfinite(x).all())
        if not fini:
            raise ValueError(f"{quoi} illisibles : colonne « {nom} » avec des valeurs absentes ou infinies")


def colonne_ordres(ordres: dict, nom: str, n: int, typ, defaut=None) -> np.ndarray:
    """Une colonne des `n` ordres, au type du moteur. La même règle pour les deux moteurs : colonne absente sans `defaut`, valeur vide
    (None, NaN), ou entier hors de portée (au-delà de SANS_LIMITE, qui déborderait en millisecondes) : refus."""
    v = ordres.get(nom)
    if v is None:
        if defaut is None:
            raise KeyError(f"ordres sans colonne « {nom} »")
        v = defaut
    v = np.broadcast_to(np.asarray(v), (n,))
    v = v if v.dtype.kind in "iubf" else v.astype(np.float64)
    if v.dtype.kind == "f" and np.isnan(v).any():
        raise ValueError(f"ordres illisibles : colonne « {nom} » avec des valeurs absentes")
    if typ is np.int64 and ((v > SANS_LIMITE) | (v < -SANS_LIMITE)).any():
        raise ValueError(f"ordres illisibles : colonne « {nom} » avec des valeurs infinies ou hors de portée")
    return np.ascontiguousarray(v, dtype=typ)


def simuler_ticks(t_ms, mid, demi, ordres: dict, latence_ms: int = 250, dist_min: float = 0.0, sans_limite: bool = False) -> dict:
    """Rejoue des ordres tick par tick. Les ticks doivent être dans l'ordre du temps (labo.donnees.acces.lire_ticks
    les rend triés) : un temps qui recule est refusé, car la recherche du tick de décision serait fausse.
    Comme dans le moteur rapide, `t_limite` (fin de séance) est obligatoire, sauf `sans_limite=True`, et un prix ou un
    demi-spread vide ou infini est refusé, ainsi qu'un ordre à l'heure, au sens, aux distances ou à la durée vides."""
    exiger_finis({"temps": t_ms, "mid": mid, "demi": demi}, "ticks aux prix ou aux coûts")
    t_ms = np.ascontiguousarray(t_ms, dtype=np.int64)
    if t_ms.shape[0] > 1 and (np.diff(t_ms) < 0).any():
        raise ValueError("ticks hors de l'ordre du temps : les trier avant de les donner au moteur au tick")
    n = np.asarray(ordres["t_dec"]).shape[0]
    t_dec = colonne_ordres(ordres, "t_dec", n, np.int64)
    t_limite = np.minimum(heures_limites(ordres, n, sans_limite, SANS_LIMITE), SANS_LIMITE)      # pas de débordement en millisecondes

    def col(nom, typ, defaut=None):
        return colonne_ordres(ordres, nom, n, typ, defaut)

    etat, t_e, p_e, t_s, p_s, p_ref = _simuler_ticks(
        t_ms, np.ascontiguousarray(mid, dtype=np.float64),
        np.ascontiguousarray(demi, dtype=np.float64), t_dec, col("sens", np.int64), col("tp", np.float64),
        col("sl", np.float64), col("duree_max", np.int64, 0), np.ascontiguousarray(t_limite),
        int(latence_ms), float(dist_min))
    return {"etat": etat, "t_entree_ms": t_e, "prix_entree": p_e, "t_sortie_ms": t_s, "prix_sortie": p_s, "prix_ref": p_ref}
