"""Question 6 : avec quel outil entrainer ici, en combien de temps, et le passage des poids appris dans la boucle portable."""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import numpy as np

from ..export_modele import mt5
from ..export_modele.fonctions_portables import probabilite
from . import passage
from .boucles import apprendre_normalisation, normaliser
from .exportateur import Modele

FILS = 2
CONTROLE = 20_000                                  # lignes ou fenetres jamais vues a l'entrainement, pour comparer les scores
LIGNES, VARIABLES = 2_000_000, 60                  # reseau a couches
SKLEARN = {"sklearn_64x32": ([64, 32], 1024), "sklearn_64x32_grand_paquet": ([64, 32], 8192), "sklearn_256x128": ([256, 128], 8192)}
SEQUENCES, T, F = 500_000, 64, 32
PAQUETS_MAX = {"convolutions_64": 488, "attention_32": 488}        # modeles lents : une demi-passe, coupee a un nombre de paquets FIXE (memes
#                                                    poids quelle que soit la charge) ; la duree d'une passe est alors estimee, et c'est dit
REFAIT = "attention_32"                            # ce modele est entraine deux fois, dans deux processus : memes poids au bit pres ?
SOUS_VERROU_S = 570                                # un groupe est arrete avant dix minutes ; les modeles deja finis sont gardes, le reste reprend
ESSAIS_GROUPE = 4
JAX = {
    "couches_64x64": ("couches", {"tailles": [VARIABLES, 64, 64, 1]}, 1024),
    "couches_256x256x256": ("couches", {"tailles": [VARIABLES, 256, 256, 256, 1]}, 1024),
    "gru_32": ("gru", {"T": T, "F": F, "H": 32}, 512),
    "gru_64": ("gru", {"T": T, "F": F, "H": 64}, 512),
    "lstm_32": ("lstm", {"T": T, "F": F, "H": 32}, 512),
    "convolutions_32": ("convolutions", {"T": T, "F": F, "C": 32, "K": 3, "dil": [1, 2, 4, 8, 16]}, 512),
    "convolutions_64": ("convolutions", {"T": T, "F": F, "C": 64, "K": 3, "dil": [1, 2, 4, 8, 16]}, 512),
    "attention_32": ("attention", {"T": T, "F": F, "D": 32, "M": 4}, 512),
}
GROUPES = (("sklearn_64x32", "sklearn_64x32_grand_paquet", "sklearn_256x128", "couches_64x64", "couches_256x256x256", "gru_32", "lstm_32"),
           ("gru_64", "convolutions_32"), ("convolutions_64", "attention_32", "attention_32_refait"))      # trois passages sous le verrou
CHAINE_TOUJOURS = ("sklearn_64x32",)               # entraine -> boucle portable -> MT5 (n'a pas besoin de la bibliotheque facultative)
CHAINE_BIBLIOTHEQUE = ("couches_64x64", "gru_32", "lstm_32", "convolutions_32", "attention_32")
PYTHON_ENV = "bin/python"


def _lancer(groupe: dict, travail: Path, limite_s: int = SOUS_VERROU_S, verrou: str | None = None) -> dict:
    """Les entrainements d'un groupe {nom: commande}, l'un apres l'autre, chacun dans son processus, deux fils. Le groupe entier passe derriere le
    verrou de la machine s'il est donne (VERROU_LOURD) : une seule attente, moins de dix minutes sous le verrou. Un groupe trop lent est
    arrete puis repris au premier modele non fini, recommence en entier : la charge de la machine ne change jamais les poids."""
    env = os.environ | {k: str(FILS) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS")}
    script = travail / "groupe.sh"
    lignes = ["set -e"]
    for nom, c in groupe.items():
        f = shlex.quote(str(travail / nom))
        (travail / f"{nom}.sortie").unlink(missing_ok=True)
        lignes += [f"if [ ! -s {f}.sortie ]; then {shlex.join(map(str, c))} > {f}.encours; mv {f}.encours {f}.sortie; fi"]
    script.write_text("\n".join(lignes) + "\n")
    avant = ["flock", "-E", "99", "-w", "3000", verrou] if verrou else []
    for _ in range(ESSAIS_GROUPE):                     # 99 : le verrou n'est pas venu en 3000 s, on redemande sans jamais passer outre ; 124 : trop lent
        r = subprocess.run(avant + ["timeout", str(limite_s), "bash", str(script)], capture_output=True, text=True, env=env, cwd=mt5.RACINE)
        if r.returncode not in (99, 124):
            break
        if r.returncode == 124:
            passage.REPRISES.append("entrainement de " + ", ".join(n for n in groupe if not (travail / f"{n}.sortie").exists()))
            print(f"   ATTENTION : groupe arrete apres {limite_s} s sous le verrou ; reprise : {passage.REPRISES[-1]}", flush=True)
    if r.returncode != 0:
        raise mt5.Echec(f"entrainements {list(groupe)} : code {r.returncode} {r.stderr[-1200:]}")
    res = {}
    for nom in groupe:
        res[nom] = e = json.loads((travail / f"{nom}.sortie").read_text().strip().splitlines()[-1])
        coupe = "" if e.get("passe_complete", True) else (f" (ESTIMEE : passe coupee a {e['sequences_faites']} sequences sur {e['sequences_par_passe']}, "
                                                          f"nombre fixe d'avance, {e['duree_s']} s mesurees)")
        print(f"   {nom} : une passe en {e['duree_d_une_passe_s']} s{coupe}, {e['memoire_max_mo']} Mo, charge {e['charge_machine']}", flush=True)
    return res


def donnees_tableau(travail: Path) -> tuple:
    """2 millions de lignes, normalisees en double avec la boucle portable puis passees en simple precision pour la bibliotheque. Par morceaux :
    jamais plus de quelques centaines de Mo en memoire. Rend les lignes de controle, brutes."""
    rng = np.random.default_rng(passage.GRAINE + 6)
    n, morceau = LIGNES + CONTROLE, 100_000
    ordre = 10.0 ** rng.uniform(-3, 3, VARIABLES)
    z = np.lib.format.open_memmap(travail / "tableau_z.npy", "w+", np.float32, (n, VARIABLES))
    y = np.empty(n, np.float32)
    centre = None
    for d in range(0, n, morceau):
        x = rng.standard_normal((min(morceau, n - d), VARIABLES)) * ordre
        x[rng.random(x.shape) < 0.02] = np.nan
        if centre is None:                                           # le premier morceau (entrainement) suffit pour l'essai
            centre, echelle = apprendre_normalisation(x)
        a = normaliser(x, centre, echelle, passage.BORNE)
        z[d:d + len(x)] = a.astype(np.float32)
        y[d:d + len(x)] = a[:, 0] - 0.8 * a[:, 1] * a[:, 2] + 0.5 * np.maximum(a[:, 3], 0) + rng.standard_normal(len(x)) > 0.2
    z.flush()
    np.save(travail / "tableau_y.npy", y)
    return x[-CONTROLE:].copy(), centre, echelle


def donnees_series(travail: Path) -> tuple:
    rng = np.random.default_rng(passage.GRAINE + 7)
    n = SEQUENCES + CONTROLE + 2 * T
    x = rng.standard_normal((n, F)) * 10.0 ** rng.uniform(-3, 3, F)
    x[rng.random((n, F)) < 0.02] = np.nan
    centre, echelle = apprendre_normalisation(x[:SEQUENCES])
    z = normaliser(x, centre, echelle, passage.BORNE)
    c = np.cumsum(z[:, 0])
    m = np.convolve(z[:, 1], np.ones(20) / np.sqrt(20))[:n]
    s = np.r_[np.zeros(32), c[32:] - c[:-32]] / 6 - 0.8 * m * z[:, 2]
    fin = (s + 0.5 * rng.standard_normal(n) > 0).astype(np.float32)
    np.save(travail / "series_z.npy", z.astype(np.float32))
    np.save(travail / "series_y.npy", fin[T - 1:])                   # la cible de la fenetre i est lue a sa derniere ligne
    debut = SEQUENCES + T                                            # fenetres de controle : aucune ligne commune avec l'entrainement
    return x[debut:debut + CONTROLE + T - 1].copy(), centre, echelle, debut


def ecart(labo: np.ndarray, biblio: np.ndarray) -> dict:
    """Score de la boucle portable contre score de la bibliotheque : plus grand ecart, decisions changees a 99 seuils (les centiles des scores)."""
    b = biblio.astype(np.float64)
    seuils = np.quantile(labo, np.arange(1, 100) / 100)
    change = sum(int(((labo >= q) != (b >= q)).sum()) for q in seuils)
    return {"scores": int(labo.size), "scores_differents": int((labo != b).sum()), "ecart_max": float(np.abs(labo - b).max()),
            "ecart_type_des_scores": float(labo.std()), "decisions": int(labo.size * 99), "decisions_changees": change}


def lancer(travail: Path, noter=None, env: Path | None = None) -> dict:
    python = Path(env or "/tmp/scalpia_reseaux_env") / PYTHON_ENV
    res = {"fils": FILS, "scikit_learn": {}, "bibliotheque": {}, "chaine_complete": {}, "sautes": [], "bibliotheque_presente": False, "refait": {},
           "nombre_de_paquets": {}}

    def chaine(nom, m, x, centre, echelle, n, brut_biblio):
        z = normaliser(x, centre, echelle, passage.BORNE)
        labo = m.scores(z) if m.famille == "couches" else m.scores(z, n)
        res["chaine_complete"][nom] = e = {"poids": m.nb_poids, "bibliotheque_contre_labo": ecart(probabilite(labo, 1.0) if nom.startswith("sklearn") else labo,
                                                                                                   brut_biblio)}
        r = passage.mesurer(f"r6_{nom}", m, x, centre, echelle, n, travail)
        s = next(v for v in r.values() if isinstance(v, dict))
        e |= {"mql5_contre_labo": s["score"], "us_boucle_mql5": s["us_boucle"], "us_labo": s["us_labo"]}
        res["build_mt5"] = r["build_mt5"]
        print(f"   {nom} dans MT5 : {s['score']['differentes']} differences ; bibliotheque : ecart {e['bibliotheque_contre_labo']['ecart_max']:.1e}, "
              f"{e['bibliotheque_contre_labo']['decisions_changees']} decisions changees", flush=True)
        if noter:
            noter(res)

    def lire(chemin):
        d = np.load(chemin)
        return d, {k[6:]: d[k] for k in d.files if k.startswith("poids_")}

    x, centre, echelle = donnees_tableau(travail)
    groupe = {}
    for nom, (cachees, paquet) in SKLEARN.items():
        reglage = travail / f"{nom}.json"
        reglage.write_text(json.dumps({
            "donnees": str(travail / "tableau_z.npy"), "cible": str(travail / "tableau_y.npy"), "graine": 1, "lignes": LIGNES, "cachees": cachees,
            "paquet": paquet, "passes": 1, "sortie": str(travail / f"{nom}.npz")}))
        groupe[nom] = [sys.executable, "-m", "labo.experiences.export_reseaux.entrainer_sklearn", reglage]
    presente = python.exists()
    res["bibliotheque_presente"] = presente
    if presente:
        xs, cs, es, debut = donnees_series(travail)
        processeurs = sorted(os.sched_getaffinity(0))[-FILS:]
        for nom, (famille, dims, paquet) in [*JAX.items(), (f"{REFAIT}_refait", JAX[REFAIT])]:
            plat, reglage = famille == "couches", travail / f"{nom}.json"
            reglage.write_text(json.dumps({
                "famille": famille, "dims": dims, "donnees": str(travail / ("tableau_z.npy" if plat else "series_z.npy")),
                "cible": str(travail / ("tableau_y.npy" if plat else "series_y.npy")), "sequences": LIGNES if plat else SEQUENCES, "paquet": paquet,
                "pas": 1e-3, "graine": 1, "paquets_max": PAQUETS_MAX.get(nom.removesuffix("_refait")), "premier_controle": LIGNES if plat else debut, "controle": CONTROLE,
                "sortie": str(travail / f"{nom}.npz"), "processeurs": processeurs}))
            groupe[nom] = [python, Path(__file__).with_name("entrainer_jax.py"), reglage]
    else:
        res["sautes"].append(f"bibliotheque de reseaux profonds absente ({python}) : lancer labo/experiences/export_reseaux/installer.sh ; "
                             "GRU, LSTM, convolutions et attention ne sont pas entraines ici")
    for membres in GROUPES:
        noms = [n for n in groupe if n in membres]
        for nom, e in (_lancer({n: groupe[n] for n in noms}, travail, verrou=os.environ.get("VERROU_LOURD")) if noms else {}).items():
            res["scikit_learn" if nom in SKLEARN else "bibliotheque"][nom] = e
        if noter:
            noter(res)
    if presente:
        for nom, (famille, _, paquet) in JAX.items():
            prevus = (LIGNES if famille == "couches" else SEQUENCES) // paquet
            res["nombre_de_paquets"][nom] = passage.constat([min(prevus, PAQUETS_MAX.get(nom, prevus)) * paquet],
                                                            [res["bibliotheque"][nom]["sequences_faites"]])
        a, b = (np.load(travail / f"{n}.npz") for n in (REFAIT, f"{REFAIT}_refait"))
        res["refait"][REFAIT] = passage.constat(*(np.concatenate([d[k].ravel() for k in sorted(a.files)]) for d in (a, b)))
        print(f"   {REFAIT} entraine deux fois : {res['refait'][REFAIT]['differentes']} poids ou scores differents", flush=True)
    for nom in SKLEARN:
        if nom in CHAINE_TOUJOURS:
            d, poids = lire(travail / f"{nom}.npz")
            chaine(nom, Modele("couches", {"tailles": [VARIABLES, *SKLEARN[nom][0], 1]}, poids), x, centre, echelle, CONTROLE, d["proba"])
    for nom in CHAINE_BIBLIOTHEQUE if presente else ():
        d, poids = lire(travail / f"{nom}.npz")
        famille, dims, _ = JAX[nom]
        plat = famille == "couches"
        chaine(nom, Modele(famille, dims, poids), x if plat else xs, *((centre, echelle) if plat else (cs, es)), CONTROLE, d["scores"])
    return res
