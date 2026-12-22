"""Question 5 : un modele ONNX mis DANS le source .mq5 (tableau d'octets) et execute par MT5 : est-ce possible, est-ce identique ?

Le moteur ONNX n'est pas dans MT5 lui-meme : le build 6415 charge C:\\ProgramData\\MetaQuotes\\ML\\onnxruntime.dll, un fichier que le terminal va
chercher a part. S'il manque, la sonde le dit et la comparaison dans MT5 n'est pas faite ; rien n'est telecharge ni pose par ce programme.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np
import onnx
import onnxruntime
from onnx import TensorProto, helper, numpy_helper

from ..export_modele import mt5
from ..export_modele.exporter import tableau
from . import passage
from .boucles import apprendre_normalisation, normaliser
from .exportateur import Modele, couches_au_hasard, gru_au_hasard

MODELES = ("lightgbm_300x31", "couches_64x64", "couches_256x256x256x256", "gru_64x32x32")
N, NV, ARBRES = 50_000, 60, 300
OPSET, IR = 14, 8                                  # formats anciens, acceptes par les moteurs d'il y a plusieurs annees
MOTEUR = mt5.MT5_RACINE / "prefix" / "drive_c" / "ProgramData" / "MetaQuotes" / "ML" / "onnxruntime.dll"

PROGRAMME = """
double OnTester()
  {
   float x[],s[],e[],y[];
   if(!Lire("export_x.bin",x)) return(-1);
   ResetLastError();
   const long h=OnnxCreateFromBuffer(P_onnx,ONNX_DEFAULT);
   Print("EXPORT octets=",ArraySize(P_onnx)," ouvert=",(h==INVALID_HANDLE) ? 0 : 1," erreur=",GetLastError());
   if(h==INVALID_HANDLE) return(0);
   const long fi[]={@FORME@},fo[]={1,1};
   if(!OnnxSetInputShape(h,0,fi) || !OnnxSetOutputShape(h,0,fo)) { Print("EXPORT_ERREUR forme ",GetLastError()); return(-1); }
   ArrayResize(s,@N@);
   ArrayResize(e,@TAILLE@);
   ArrayResize(y,1);
   const ulong t0=GetMicrosecondCount();
   for(int i=0;i<@N@;i++)
     {
      ArrayCopy(e,x,0,i*@PAS@,@TAILLE@);
      if(!OnnxRun(h,ONNX_NO_CONVERSION,e,y)) { Print("EXPORT_ERREUR execution ",GetLastError()); return(-1); }
      s[i]=y[0];
     }
   Print("EXPORT us=",DoubleToString((double)(GetMicrosecondCount()-t0)/@N@,3));
   OnnxRelease(h);
   if(!Ecrire("export_s.bin",s)) return(-1);
   return(1);
  }
"""


def _modele(noeuds, entree, poids) -> bytes:
    g = helper.make_graph(noeuds, "modele", [helper.make_tensor_value_info("x", TensorProto.FLOAT, entree)],
                          [helper.make_tensor_value_info("y", TensorProto.FLOAT, [None, 1])],
                          [numpy_helper.from_array(np.asarray(v), k) for k, v in poids.items()])
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", OPSET)], ir_version=IR)
    onnx.checker.check_model(m)
    return m.SerializeToString()


def onnx_couches(m: Modele) -> bytes:
    t, w, b, noeuds, poids, p, q, e = m.dims["tailles"], m.poids["poids"], m.poids["biais"], [], {}, 0, 0, "x"
    for c, (ne, ns) in enumerate(zip(t, t[1:])):
        poids[f"w{c}"], poids[f"b{c}"] = w[p:p + ne * ns].reshape(ne, ns).astype(np.float32), b[q:q + ns].astype(np.float32)
        p, q, fin = p + ne * ns, q + ns, c == len(t) - 2
        noeuds.append(helper.make_node("Gemm", [e, f"w{c}", f"b{c}"], ["y" if fin else f"a{c}"]))
        if not fin:
            noeuds.append(helper.make_node("Relu", [f"a{c}"], [f"r{c}"]))
        e = f"r{c}"
    return _modele(noeuds, [None, t[0]], poids)


def onnx_gru(m: Modele) -> bytes:
    F, H, w = m.dims["F"], m.dims["H"], m.poids
    W = w["W"].reshape(3, F, H).transpose(0, 2, 1).reshape(1, 3 * H, F).astype(np.float32)
    R = w["U"].reshape(3, H, H).transpose(0, 2, 1).reshape(1, 3 * H, H).astype(np.float32)
    B = np.concatenate([w["B"], np.zeros(3 * H)]).reshape(1, 6 * H).astype(np.float32)
    noeuds = [helper.make_node("GRU", ["x", "W", "R", "B"], ["", "h"], hidden_size=H, linear_before_reset=0),
              helper.make_node("Reshape", ["h", "forme"], ["h2"]), helper.make_node("Gemm", ["h2", "ws", "bs"], ["y"])]
    return _modele(noeuds, [m.dims["T"], None, F], {"W": W, "R": R, "B": B, "forme": np.array([-1, H], np.int64),
                                                    "ws": w["ws"].reshape(H, 1).astype(np.float32), "bs": w["bs"].astype(np.float32)})


def onnx_arbres(booster, nv: int) -> bytes:
    from onnxmltools import convert_lightgbm
    from onnxmltools.convert.common.data_types import FloatTensorType
    m = convert_lightgbm(booster, initial_types=[("x", FloatTensorType([None, nv]))], target_opset=OPSET)
    m.ir_version = IR
    return m.SerializeToString()


def session(o: bytes, fils: int = 1, optimiser: bool = True):
    r = onnxruntime.SessionOptions()
    r.intra_op_num_threads = fils
    if not optimiser:
        r.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_DISABLE_ALL
    s = onnxruntime.InferenceSession(o, r, providers=["CPUExecutionProvider"])
    nom = s.get_inputs()[0].name
    return lambda x: np.ascontiguousarray(s.run(None, {nom: x})[0]).ravel()


def decisions(a: np.ndarray, b: np.ndarray) -> dict:
    """Decisions « score >= seuil » changees : aux 99 centiles des scores de a (seuils ordinaires), puis au pire cas (seuil pose sur chaque score)."""
    a, b = a.astype(np.float64), b.astype(np.float64)
    q = np.quantile(a, np.arange(1, 100) / 100)
    return {"seuils_ordinaires": int(sum(((a >= s) != (b >= s)).sum() for s in q)), "decisions": int(99 * a.size),
            "scores_passes_sous_leur_propre_valeur": int((b < a).sum()),
            "part_sous_leur_propre_valeur": round(float((b < a).mean()), 4), "ecart_max": float(np.abs(a - b).max()), "ecart_type_des_scores": float(a.std())}


def confronter(un: np.ndarray, labo: np.ndarray, s: np.ndarray) -> dict:
    """Les sorties d'ONNX dans MT5 (s) contre celles d'onnxruntime en Python (un) et contre le score du laboratoire."""
    return {"contre_onnxruntime_python": mt5.comparer(un, s), "decisions": decisions(un, s), "contre_labo": decisions(labo, s)}


def _entrainer_arbres(rng, x, z):
    import lightgbm as lgb
    y = z[:, 0] - 0.5 * z[:, 1] * z[:, 2] + rng.standard_normal(len(z))
    p = {"objective": "regression", "num_leaves": 31, "learning_rate": 0.05, "verbosity": -1, "num_threads": 1, "seed": 1, "deterministic": True,
         "force_row_wise": True}
    return lgb.train(p, lgb.Dataset(x, y, params={"verbosity": -1}), ARBRES)


def lancer(travail: Path, noter=None) -> dict:
    rng = np.random.default_rng(passage.GRAINE + 5)
    res = {"onnxruntime_python": onnxruntime.__version__, "opset": OPSET, "vecteurs": N, "moteur_attendu": str(MOTEUR), "moteur_sur_le_disque": MOTEUR.exists(),
           "moteur_present_dans_mt5": False, "sonde": {}, "modeles": {}, "octets_recus": {}, "comparaison_simulee": {}, "contre_epreuve": {}}
    # entrees d'allure ordinaire (les cas extremes donneraient des ecarts trompeurs), 2 % de valeurs absentes
    brut = rng.standard_normal((20000 + N, NV)) * 10.0 ** rng.uniform(-3, 3, NV) + rng.uniform(-5, 5, NV)
    brut[rng.random(brut.shape) < 0.02] = np.nan
    centre, echelle = apprendre_normalisation(brut[:20000])
    app, x = brut[:20000], brut[20000:]
    z = normaliser(x, centre, echelle, passage.BORNE)
    arbres, T, F = _entrainer_arbres(rng, app, normaliser(app, centre, echelle, passage.BORNE)), 64, 32
    petit, grand, gru = couches_au_hasard(rng, NV, [64, 64]), couches_au_hasard(rng, NV, [256] * 4), gru_au_hasard(rng, T, F, 32)
    for m in (petit, grand, gru):                          # poids en simple precision des deux cotes : seul le calcul differe
        m.poids = {k: v.astype(np.float32).astype(np.float64) for k, v in m.poids.items()}
    n_gru = 10_000
    serie = z[:n_gru + T - 1, :F].copy()
    fen = lambda a: a[np.arange(n_gru)[:, None] + np.arange(T)].transpose(1, 0, 2)  # noqa: E731   (T, fenetres, F)
    cas = {"lightgbm_300x31": (onnx_arbres(arbres, NV), x, arbres.predict(x, num_threads=1), None),
           "couches_64x64": (onnx_couches(petit), z, petit.scores(z), None),
           "couches_256x256x256x256": (onnx_couches(grand), z, grand.scores(z), None),
           "gru_64x32x32": (onnx_gru(gru), serie, gru.scores(serie, n_gru), fen)}
    assert tuple(cas) == MODELES
    for nom, (o, entree, labo, fenetres) in cas.items():
        e = res["modeles"][nom] = {"octets_onnx": len(o)}
        e32 = entree.astype(np.float32)
        lot = fenetres(e32) if fenetres else e32
        axe = 1 if fenetres else 0
        n = labo.size
        s1 = session(o)
        nb1 = min(n, 10_000)
        s1(lot[:, :1] if axe else lot[:1])
        t0 = time.perf_counter()
        un = np.concatenate([s1(lot[:, i:i + 1] if axe else lot[i:i + 1]) for i in range(nb1)])       # une prediction a la fois, comme le robot
        e["python_us_un_par_un"] = round((time.perf_counter() - t0) / nb1 * 1e6, 1)
        paquet, fils, sans = s1(lot), session(o, 2)(lot), session(o, 1, False)(lot)
        e["python_onnx_contre_labo"] = decisions(labo, paquet)
        e["onnx_contre_lui_meme"] = {"un_par_un_contre_paquet": mt5.comparer(un, paquet[:nb1]), "deux_fils_contre_un": mt5.comparer(paquet, fils),
                                     "sans_optimisation": mt5.comparer(paquet, sans)}
        pas, taille, forme = (F, T * F, f"{T},1,{F}") if fenetres else (NV, NV, f"1,{NV}")
        s = tableau("uchar", "P_onnx", np.frombuffer(o, np.uint8)) + PROGRAMME
        for k, v in {"FORME": forme, "N": nb1, "TAILLE": taille, "PAS": pas}.items():
            s = s.replace(f"@{k}@", str(v))
        lus, c, p = passage.faire(f"r5_{nom}", s, {"x": e32[:nb1 + (T - 1 if fenetres else 0)]}, {"s": np.float32}, travail, tolerer_critique=True)
        res["build_mt5"] = p["build"]
        ouvert, erreur = mt5.valeur(p, "ouvert") == 1, int(mt5.valeur(p, "erreur"))
        e["dans_mt5"] = {k: c[k] for k in ("duree_s", "source_octets", "ex5_octets", "avertissements", "memoire_metaeditor_mo")} | {
            "octets_recus_par_le_programme": int(mt5.valeur(p, "octets")), "modele_ouvert": ouvert, "erreur_mql5": erreur}
        res["octets_recus"][nom] = passage.constat([len(o)], [e["dans_mt5"]["octets_recus_par_le_programme"]])
        # la comparaison est essayee avec des sorties SIMULEES (celles de Python recopiees, puis un seul bit change) : elle tourne et elle voit
        faux = un.copy()
        res["comparaison_simulee"][nom] = confronter(un, labo[:nb1], faux)["contre_onnxruntime_python"]
        faux.view(np.uint32)[nb1 // 2] ^= 1
        res["contre_epreuve"][nom] = confronter(un, labo[:nb1], faux)["contre_onnxruntime_python"]
        if ouvert and not lus:
            raise mt5.Echec(f"ONNX {nom} : ouvert mais pas execute : {p['lignes']} {p['erreurs']}")
        if ouvert:
            res["moteur_present_dans_mt5"] = True
            e["dans_mt5"] |= {"us_par_prediction": mt5.valeur(p, "us")} | confronter(un, labo[:nb1], lus["s"])
        print(f"   {nom} : ONNX en Python contre labo {e['python_onnx_contre_labo']} ; dans MT5 : "
              f"{'execute' if ouvert else f'moteur absent (erreur {erreur})'}", flush=True)
        if noter:
            noter(res)
    # pourquoi : la ligne du journal du testeur
    j = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in sorted(travail.glob("passage_r5_*/journal.txt")))
    m = re.search(r"\S*onnxruntime\.dll[^\n]*", j) or re.search(r"ONNX: [^\n]*", j)
    res["sonde"] = {"message": m.group(0).strip() if m else None, "erreur": next(iter(res["modeles"].values()))["dans_mt5"]["erreur_mql5"]}
    return res
