"""Mesure l'entrainement d'un reseau a couches avec scikit-learn (une passe sur les donnees) et enregistre les poids.

Lance par q6_entrainement.py :  python3 -m labo.experiences.export_reseaux.entrainer_sklearn travail.json
"""
import json
import os
import resource
import sys
import time
import warnings

import numpy as np
import sklearn
from sklearn.neural_network import MLPClassifier


def main() -> None:
    g = json.load(open(sys.argv[1], encoding="utf-8"))
    x, y = np.load(g["donnees"]), np.load(g["cible"])
    app = g["lignes"]
    warnings.simplefilter("ignore")
    m = MLPClassifier(tuple(g["cachees"]), activation="relu", batch_size=g["paquet"], max_iter=g["passes"], random_state=g["graine"], shuffle=True)
    t0 = time.perf_counter()
    m.fit(x[:app], y[:app])
    duree = time.perf_counter() - t0
    np.savez(g["sortie"], proba=m.predict_proba(x[app:])[:, 1].astype(np.float64), poids_poids=np.concatenate([w.ravel() for w in m.coefs_]),
             poids_biais=np.concatenate(m.intercepts_))
    print(json.dumps({"charge_machine": round(os.getloadavg()[0], 1), "lignes": app, "variables": x.shape[1], "cachees": g["cachees"], "paquet": g["paquet"], "passes": m.n_iter_,
                      "duree_s": round(duree, 1), "duree_d_une_passe_s": round(duree / m.n_iter_, 1), "type_des_poids": str(m.coefs_[0].dtype),
                      "memoire_max_mo": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1000), "scikit-learn": sklearn.__version__}))


if __name__ == "__main__":
    main()
