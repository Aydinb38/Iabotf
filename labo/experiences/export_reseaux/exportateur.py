"""Exportateur : un reseau (couches, GRU, LSTM, convolutions, attention) et sa normalisation -> un morceau de code MQL5 autonome.

    m = gru_au_hasard(rng, T=64, F=32, H=32)            # ou Modele(famille, dims, poids) avec des poids appris
    texte = bibliotheque() + ecrire_normalisation(centre, echelle, borne) + m.ecrire()
    scores = m.scores(z)                                 # la boucle du laboratoire, sur les entrees normalisees

La bibliotheque (prefixe L_) n'est ecrite qu'une fois par fichier ; chaque modele a son prefixe (P_ par defaut). Le tout se colle dans
un seul fichier .mq5, sans fichier a cote.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import boucles
from ..export_modele.exporter import NonPorte, code_fonctions_portables, nombre, tableau

ICI = Path(__file__).parent


def _morceau(nom: str) -> str:
    return (ICI / nom).read_text(encoding="ascii")


def bibliotheque() -> str:
    return code_fonctions_portables("L") + _morceau("Reseaux.mqh")


def ecrire_normalisation(centre, echelle, borne: float, prefixe: str = "P", lignes: int = 1) -> str:
    """P_Entrees(x, debut, z) : normalise `lignes` lignes de F valeurs, prises dans x a partir de `debut`. Rend faux, sans rien lire ni
    ecrire, si x ne contient pas toutes ces lignes (historique trop court) : le robot ne prend alors aucune decision."""
    if not (np.isfinite(centre).all() and np.isfinite(echelle).all() and (np.asarray(echelle) > 0).all() and 0 < borne < np.inf):
        raise NonPorte("normalisation : centre et echelle finis, echelle et borne positives")
    if ((np.asarray(echelle) != 1.0) & (np.asarray(echelle) <= boucles.NEGLIGEABLE * np.abs(centre))).any():
        raise NonPorte("normalisation : echelle negligeable devant le centre (colonne constante mal reconnue) ; voir apprendre_normalisation")
    F = len(centre)
    return (tableau("double", f"{prefixe}_centre", np.asarray(centre), nombre) + tableau("double", f"{prefixe}_echelle", np.asarray(echelle), nombre)
            + f"""bool {prefixe}_Entrees(const double &x[],const int debut,double &z[])
  {{
   if(debut<0 || debut>ArraySize(x)-{lignes * F}) return(false);
   for(int t=0;t<{lignes};t++)
      for(int j=0;j<{F};j++)
         z[t*{F}+j]=L_Normaliser(x[debut+t*{F}+j],{prefixe}_centre[j],{prefixe}_echelle[j],{nombre(borne)});
   return(true);
  }}
""")


@dataclass
class Modele:
    famille: str                              # couches, gru, lstm, convolutions, attention
    dims: dict
    poids: dict = field(repr=False)
    act: int = 0                              # famille « couches » : numero dans boucles.ACTIVATIONS

    def __post_init__(self):
        self.poids = {k: np.ascontiguousarray(v, dtype=np.float64).ravel() for k, v in self.poids.items()}
        for k, v in self.poids.items():
            if not np.isfinite(v).all():
                raise NonPorte(f"poids « {k} » manquant ou infini")

    @property
    def nb_poids(self) -> int:
        return int(sum(v.size for v in self.poids.values()))

    def scores(self, z: np.ndarray, n: int | None = None, pas: int = 1) -> np.ndarray:
        """La boucle de reference. Sequences : z est la serie normalisee (lignes, F) ; fenetre i = lignes i*pas a i*pas+T-1."""
        w, d = self.poids, self.dims
        z = np.ascontiguousarray(z, dtype=np.float64)
        if self.famille == "couches":
            return boucles.reseau(z, np.array(d["tailles"]), self.act, w["poids"], w["biais"])
        n = (z.shape[0] - d["T"]) // pas + 1 if n is None else n
        if n < 1 or (n - 1) * pas + d["T"] > z.shape[0] or z.shape[1] != d["F"]:
            raise ValueError("serie trop courte ou mauvais nombre de variables")
        if self.famille in ("gru", "lstm"):
            return getattr(boucles, self.famille)(z, n, pas, d["T"], d["H"], w["W"], w["U"], w["B"], w["ws"], w["bs"])
        if self.famille == "convolutions":
            return boucles.convolutions(z, n, pas, d["T"], d["C"], d["K"], np.array(d["dil"]), w["W"], w["B"], w["ws"], w["bs"])
        return boucles.attention(z, n, pas, d["T"], d["D"], d["M"], *(w[k] for k in ("WE", "P", "WQ", "WO", "W1", "B1", "W2", "B2", "G", "ws", "bs")))

    def ecrire(self, prefixe: str = "P") -> str:
        """Sequences : P_Sequence(z) ; couches : P_Reseau(z, debut, activation). z est deja normalise."""
        d = dict(self.dims)
        t = _morceau(f"modele_{self.famille}.mqh")
        s = ""
        if self.famille == "couches":
            s += tableau("int", "P_tailles", d["tailles"])
            d = {"LARGE": max(d["tailles"]), "NC": len(d["tailles"]) - 1}
        elif self.famille == "convolutions":
            s += tableau("int", "P_dil", d["dil"])
            d |= {"NC": len(d["dil"]), "LARGE": max(d["F"], d["C"])}
        s += "".join(tableau("double", f"P_{k}", v, nombre) for k, v in self.poids.items())
        for k, v in d.items():
            t = t.replace(f"@{k}@", str(v))
        if "@" in t:
            raise ValueError("dimension oubliee : " + re.search(r"@\w*@?", t).group(0))
        return re.sub(r"\bP_", prefixe + "_", s + t)


# --- modeles tires au sort (poids d'une taille habituelle ; l'egalite ne depend pas de l'apprentissage) ----------------------------
def _w(rng, ne: int, ns: int, gain: float = 1.0) -> np.ndarray:
    return rng.standard_normal((ne, ns)) * gain / np.sqrt(ne)


def couches_au_hasard(rng, nv: int, cachees, act: int = 0) -> Modele:
    t = [nv, *cachees, 1]
    p = [_w(rng, a, b, 1.4).ravel() for a, b in zip(t, t[1:])]
    return Modele("couches", {"tailles": t}, {"poids": np.concatenate(p), "biais": 0.3 * rng.standard_normal(sum(t[1:]))}, act)


def _recurrent(rng, famille, portes, T, F, H):
    return Modele(famille, {"T": T, "F": F, "H": H}, {
        "W": np.concatenate([_w(rng, F, H).ravel() for _ in range(portes)]), "U": np.concatenate([_w(rng, H, H).ravel() for _ in range(portes)]),
        "B": 0.3 * rng.standard_normal(portes * H), "ws": _w(rng, H, 1), "bs": rng.standard_normal(1)})


def gru_au_hasard(rng, T, F, H):
    return _recurrent(rng, "gru", 3, T, F, H)


def lstm_au_hasard(rng, T, F, H):
    return _recurrent(rng, "lstm", 4, T, F, H)


def convolutions_au_hasard(rng, T, F, C, K, dil):
    e = [F] + [C] * (len(dil) - 1)
    return Modele("convolutions", {"T": T, "F": F, "C": C, "K": K, "dil": list(dil)}, {
        "W": np.concatenate([_w(rng, K * x, C).ravel() for x in e]), "B": 0.3 * rng.standard_normal(len(dil) * C),
        "ws": _w(rng, 2 * C, 1), "bs": rng.standard_normal(1)})


def attention_au_hasard(rng, T, F, D, M):
    if D % M:
        raise ValueError("D doit etre un multiple du nombre de tetes")
    return Modele("attention", {"T": T, "F": F, "D": D, "M": M}, {
        "WE": _w(rng, F, D), "P": 0.1 * rng.standard_normal(T * D), "WQ": np.concatenate([_w(rng, D, D).ravel() for _ in range(3)]),
        "WO": _w(rng, D, D), "W1": _w(rng, D, 2 * D), "B1": 0.1 * rng.standard_normal(2 * D), "W2": _w(rng, 2 * D, D), "B2": 0.1 * rng.standard_normal(D),
        "G": np.concatenate([np.r_[1 + 0.1 * rng.standard_normal(D), 0.1 * rng.standard_normal(D)] for _ in range(3)]),
        "ws": _w(rng, D, 1), "bs": rng.standard_normal(1)})
