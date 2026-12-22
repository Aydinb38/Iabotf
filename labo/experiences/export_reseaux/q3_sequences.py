"""Question 3 : modeles de sequences (GRU, LSTM, convolutions, attention), fenetre recalculee en entier a chaque bougie."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import passage
from .boucles import apprendre_normalisation, normaliser
from .exportateur import attention_au_hasard, convolutions_au_hasard, gru_au_hasard, lstm_au_hasard

# famille : (fabrique, [(T, F, autres dimensions..., nombre de fenetres)]) ; H = memoire, C = canaux, D = largeur, M = tetes
_D = {16: (1, 2, 4), 32: (1, 2, 4, 8), 64: (1, 2, 4, 8, 16), 128: (1, 2, 4, 8, 16, 32)}
CAS = {
    "gru": (gru_au_hasard, [(16, 8, 16, 200_000), (32, 16, 32, 100_000), (64, 32, 32, 50_000), (64, 32, 64, 30_000), (128, 64, 64, 10_000),
                            (128, 64, 128, 5_000)]),
    "lstm": (lstm_au_hasard, [(16, 8, 16, 200_000), (32, 16, 32, 100_000), (64, 32, 32, 40_000), (64, 32, 64, 20_000), (128, 64, 64, 10_000),
                              (128, 64, 128, 5_000)]),
    "convolutions": (lambda r, T, F, C: convolutions_au_hasard(r, T, F, C, 3, _D[T]),
                     [(16, 8, 16, 200_000), (32, 16, 32, 200_000), (64, 32, 32, 200_000), (64, 32, 64, 100_000), (128, 64, 64, 30_000),
                      (128, 64, 128, 15_000)]),
    "attention": (attention_au_hasard, [(16, 8, 16, 2, 200_000), (32, 16, 32, 4, 50_000), (64, 32, 32, 4, 20_000), (64, 32, 64, 4, 10_000),
                                        (128, 64, 64, 4, 5_000), (128, 64, 128, 8, 2_000)]),
}
N_CONTRE = 5_000
CONTRE = {
    "gru": ("(1.0-pz[k])*pn[k]+pz[k]*h[k]", "pn[k]+pz[k]*(h[k]-pn[k])"),
    "lstm": ("g[2*H+k]*c[k]+g[k]*g[3*H+k]", "c[k]+g[k]*g[3*H+k]-(1.0-g[2*H+k])*c[k]"),
    "convolutions": ("for(int q=0;q<K;q++)", "for(int q=K-1;q>=0;q--)"),
    "attention": ("L_Exp(p[u]-haut)", "L_Exp(p[u])"),
}


def nom_cas(cas) -> str:
    return "x".join(map(str, cas[:-1]))


def lancer(travail: Path, noter=None) -> dict:
    rng = np.random.default_rng(passage.GRAINE + 3)
    res = {"borne": passage.BORNE, "familles": {f: {} for f in CAS}, "contre_epreuve": {}, "depart_libre": {}}
    for f, (fabrique, cas) in CAS.items():
        for c in cas:
            T, F, n = c[0], c[1], c[-1]
            forme = passage.allure(rng, F)
            centre, echelle = apprendre_normalisation(passage.entrees(rng, 20000, F, 0.0, forme))
            x = passage.entrees(rng, n + T - 1, F, 0.01, forme)
            m = fabrique(rng, *c[:-1])
            r = passage.mesurer(f"r3_{f}_{nom_cas(c)}", m, x, centre, echelle, n, travail)
            res["familles"][f][nom_cas(c)] = r
            res["build_mt5"] = r["build_mt5"]
            s = r["score"]
            print(f"   {f} {nom_cas(c)} : {s['score']['differentes']} differences sur {n}, {s['us_boucle']:.0f} us, labo {s['us_labo']:.0f} us", flush=True)
            if noter:
                noter(res)
            if c is cas[0]:                          # la meme fenetre, seule ou au milieu de la serie : meme score
                z = normaliser(x, centre, echelle, passage.BORNE)
                entier = m.scores(z, n)
                k = rng.integers(0, n, 500)
                seul = np.array([m.scores(z[i:i + T], 1)[0] for i in k])
                res["depart_libre"][f] = passage.mt5.comparer(entier[k], seul)
                n2 = N_CONTRE
                r = passage.mesurer(f"r3_contre_{f}", m, x[:n2 + T - 1], centre, echelle, n2, travail, changer=CONTRE[f])
                res["contre_epreuve"][f] = r["score"]["score"]
    return res
