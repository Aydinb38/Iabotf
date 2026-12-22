"""Entraine un reseau avec la bibliotheque de reseaux profonds JAX (processeur seul, simple precision), mesure la duree, enregistre les poids.

Lance par q6_entrainement.py avec le Python de l'environnement a part (installer.sh) :
    env/bin/python entrainer_jax.py travail.json
Le fichier travail.json donne : famille, dims, donnees (.npy : entrees deja normalisees en simple precision, une ligne par bougie), cible (.npy),
nombre de sequences, taille de paquet, pas d'apprentissage, graine, nombre maximal de paquets, fichier de sortie (.npz), processeurs a utiliser.
L'entrainement s'arrete a un nombre de paquets fixe d'avance, jamais sur une duree : une machine chargee donne les memes poids, plus tard.
Les formules sont celles de boucles.py ; c'est la boucle portable, jamais ce programme, qui donnera les scores ensuite.
"""
import json
import os
import resource
import sys
import time

REGLAGE = json.load(open(sys.argv[1], encoding="utf-8"))
os.sched_setaffinity(0, REGLAGE["processeurs"])           # la bibliotheque prend autant de fils que de processeurs permis
os.environ["JAX_PLATFORMS"] = "cpu"

import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402
import numpy as np  # noqa: E402
import optax  # noqa: E402


def au_hasard(cle, ne, ns, gain=1.0):
    return jax.random.normal(cle, (ne, ns), jnp.float32) * gain / np.sqrt(ne)


def creer(famille, d, cle):
    k = iter(jax.random.split(cle, 64))
    z = lambda n: jnp.zeros(n, jnp.float32)  # noqa: E731
    if famille == "couches":
        t = d["tailles"]
        return {"w": [au_hasard(next(k), a, b, 1.4) for a, b in zip(t, t[1:])], "b": [z(b) for b in t[1:]]}
    if famille in ("gru", "lstm"):
        g = 3 if famille == "gru" else 4
        b = np.zeros((g, d["H"]), np.float32)
        if famille == "lstm":
            b[2] = 1.0                                     # oubli : biais 1 au depart, usage courant
        return {"W": jnp.stack([au_hasard(next(k), d["F"], d["H"]) for _ in range(g)]), "U": jnp.stack([au_hasard(next(k), d["H"], d["H"]) for _ in range(g)]),
                "B": jnp.asarray(b), "ws": au_hasard(next(k), d["H"], 1), "bs": z(1)}
    if famille == "convolutions":
        e = [d["F"]] + [d["C"]] * (len(d["dil"]) - 1)
        return {"W": [jnp.stack([au_hasard(next(k), x * d["K"], d["C"])[:x] for _ in range(d["K"])]) for x in e], "B": jnp.zeros((len(e), d["C"]), jnp.float32),
                "ws": au_hasard(next(k), 2 * d["C"], 1), "bs": z(1)}
    D = d["D"]
    return {"WE": au_hasard(next(k), d["F"], D), "P": 0.02 * jax.random.normal(next(k), (d["T"], D), jnp.float32),
            "WQ": jnp.stack([au_hasard(next(k), D, D) for _ in range(3)]), "WO": au_hasard(next(k), D, D), "W1": au_hasard(next(k), D, 2 * D),
            "B1": z(2 * D), "W2": au_hasard(next(k), 2 * D, D), "B2": z(D), "G": jnp.stack([jnp.stack([jnp.ones(D, jnp.float32), z(D)])] * 3),
            "ws": au_hasard(next(k), D, 1), "bs": z(1)}


def score(famille, d, p, x):
    """x : (paquet, variables) pour les couches, (paquet, T, F) pour les sequences."""
    if famille == "couches":
        for i, (w, b) in enumerate(zip(p["w"], p["b"])):
            x = x @ w + b
            if i < len(p["w"]) - 1:
                x = jax.nn.relu(x)
        return x[:, 0]
    if famille == "gru":
        def pas(h, e):
            a = jnp.einsum("bf,gfh->gbh", e, p["W"]) + p["B"][:, None]
            z = jax.nn.sigmoid(a[0] + h @ p["U"][0])
            r = jax.nn.sigmoid(a[1] + h @ p["U"][1])
            n = jnp.tanh(a[2] + (r * h) @ p["U"][2])
            return (1 - z) * n + z * h, None
        h, _ = jax.lax.scan(pas, jnp.zeros((x.shape[0], d["H"]), x.dtype), x.transpose(1, 0, 2))
        return h @ p["ws"][:, 0] + p["bs"][0]
    if famille == "lstm":
        def pas(hc, e):
            h, c = hc
            a = jnp.einsum("bf,gfh->gbh", e, p["W"]) + jnp.einsum("bf,gfh->gbh", h, p["U"]) + p["B"][:, None]
            c = jax.nn.sigmoid(a[2]) * c + jax.nn.sigmoid(a[0]) * jnp.tanh(a[3])
            return (jax.nn.sigmoid(a[1]) * jnp.tanh(c), c), None
        z = jnp.zeros((x.shape[0], d["H"]), x.dtype)
        (h, _), _ = jax.lax.scan(pas, (z, z), x.transpose(1, 0, 2))
        return h @ p["ws"][:, 0] + p["bs"][0]
    if famille == "convolutions":
        a = x
        for i, w in enumerate(p["W"]):                     # w : (K, entrees, C), le point q regarde q*dilatation pas en arriere
            r = jax.lax.conv_general_dilated(a, w[::-1], (1,), [((d["K"] - 1) * d["dil"][i], 0)], rhs_dilation=(d["dil"][i],),
                                             dimension_numbers=("NWC", "WIO", "NWC"))
            r = jax.nn.relu(r + p["B"][i])
            a = a + r if i else r
        return jnp.concatenate([a[:, -1], a.mean(axis=1)], axis=1) @ p["ws"][:, 0] + p["bs"][0]
    D, M, T = d["D"], d["M"], d["T"]

    def norme(h, g):
        m = h.mean(axis=-1, keepdims=True)
        return (h - m) / jnp.sqrt(((h - m) ** 2).mean(axis=-1, keepdims=True) + 1e-5) * g[0] + g[1]
    h = x @ p["WE"] + p["P"]
    a = norme(h, p["G"][0])
    q, k, v = (( a @ p["WQ"][i]).reshape(-1, T, M, D // M) for i in range(3))
    s = jax.nn.softmax(jnp.einsum("btml,buml->bmtu", q, k) / np.sqrt(D // M), axis=-1)
    h = h + jnp.einsum("bmtu,buml->btml", s, v).reshape(-1, T, D) @ p["WO"]
    h = h + jax.nn.relu(norme(h, p["G"][1]) @ p["W1"] + p["B1"]) @ p["W2"] + p["B2"]
    return norme(h, p["G"][2]).mean(axis=1) @ p["ws"][:, 0] + p["bs"][0]


def en_tableaux(famille, p):
    """Les poids dans le rangement de boucles.py (entree par entree)."""
    n = lambda v: np.asarray(v).ravel()  # noqa: E731
    if famille == "couches":
        return {"poids": np.concatenate([n(w) for w in p["w"]]), "biais": np.concatenate([n(b) for b in p["b"]])}
    if famille == "convolutions":
        return {"W": np.concatenate([n(w) for w in p["W"]]), "B": n(p["B"]), "ws": n(p["ws"]), "bs": n(p["bs"])}
    return {k: n(v) for k, v in p.items()}


def main():
    g = REGLAGE
    famille, d = g["famille"], g["dims"]
    donnees, cible = jnp.asarray(np.load(g["donnees"])), jnp.asarray(np.load(g["cible"]))
    T = d.get("T", 1)
    n, lot = g["sequences"], g["paquet"]
    ordre = np.random.default_rng(g["graine"]).permutation(n)
    optimiseur = optax.adam(g["pas"])

    def prendre(i):
        return donnees[i] if famille == "couches" else donnees[i[:, None] + jnp.arange(T)]

    def perte(p, i):
        s = score(famille, d, p, prendre(i))
        return optax.sigmoid_binary_cross_entropy(s, cible[i]).mean()

    @jax.jit
    def etape(p, o, i):
        v, grad = jax.value_and_grad(perte)(p, i)
        maj, o = optimiseur.update(grad, o)
        return optax.apply_updates(p, maj), o, v

    def depart():
        p = creer(famille, d, jax.random.PRNGKey(g["graine"]))
        return p, optimiseur.init(p)
    paquets = [jnp.asarray(ordre[k:k + lot]) for k in range(0, n - lot + 1, lot)]
    p, o = depart()
    t0 = time.perf_counter()
    jax.block_until_ready(etape(p, o, paquets[0]))
    compilation = time.perf_counter() - t0
    empreintes = []
    for _ in range(2):                                     # deux fois le meme debut d'entrainement : memes poids ?
        p, o = depart()
        for i in paquets[:20]:
            p, o, _ = etape(p, o, i)
        empreintes.append(np.concatenate(list(en_tableaux(famille, p).values())))
    p, o = depart()
    pertes, faits = [], 0
    t0 = time.perf_counter()
    for i in paquets[:g["paquets_max"]]:
        p, o, v = etape(p, o, i)
        pertes.append(float(v))                            # attend la fin de l'etape
        faits += 1
    duree = time.perf_counter() - t0
    juger = jax.jit(lambda p, i: score(famille, d, p, prendre(i)))
    ids = np.arange(g["premier_controle"], g["premier_controle"] + g["controle"])
    s = np.concatenate([np.asarray(juger(p, jnp.asarray(ids[k:k + 1000]))) for k in range(0, len(ids), 1000)])
    np.savez(g["sortie"], scores=s, **{f"poids_{k}": v for k, v in en_tableaux(famille, p).items()})
    dixieme = max(1, len(pertes) // 10)
    print(json.dumps({
        "sequences_par_passe": len(paquets) * lot, "sequences_faites": faits * lot, "passe_complete": faits == len(paquets), "paquet": lot,
        "duree_s": round(duree, 1), "duree_d_une_passe_s": round(duree * len(paquets) / faits, 1), "compilation_s": round(compilation, 1),
        "memoire_max_mo": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1000), "fils": len(g["processeurs"]),
        "perte_debut": round(float(np.mean(pertes[:dixieme])), 4), "perte_fin": round(float(np.mean(pertes[-dixieme:])), 4),
        "charge_machine": round(os.getloadavg()[0], 1), "meme_graine_memes_poids": bool(np.array_equal(*empreintes)), "jax": jax.__version__}))


main()
