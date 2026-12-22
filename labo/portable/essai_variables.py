"""Points 3 a 7 sur des series fabriquees : egalite au bit pres avec le vrai MT5, contre-epreuves, depart a froid, avenir."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from labo.experiences.export_modele import mt5

from . import generer, mutation, primitives, series, variables
from .primitives import BRUTES, Serie, serie
from .variables import NOMS, PAR_NOM, TABLE

GRAINE = 20270101
LIGNES = [v.nom for v in TABLE]

LIRE_SERIES = r"""
void Remplir(Serie &S,const double &a[],const int n,const int ind)
  {
   S.ind=ind;
   SerieTaille(S,n);
   for(int i=0;i<n;i++)
     {
      S.t[i]=(long)a[i]; S.o[i]=a[n+i]; S.h[i]=a[2*n+i]; S.l[i]=a[3*n+i]; S.c[i]=a[4*n+i];
      S.n[i]=(long)a[5*n+i]; S.hau[i]=(long)a[6*n+i]; S.bai[i]=(long)a[7*n+i];
      S.sm[i]=a[8*n+i]; S.sx[i]=a[9*n+i]; S.sd[i]=a[10*n+i]; S.cp[i]=a[11*n+i]; S.tj[i]=(long)a[12*n+i];
      SerieDeduire(S,i);
     }
  }
union Bits64 { double d; ulong u; };
bool Pareil(const double a,const double b)
  {
   if(a!=a && b!=b) return(true);
   Bits64 x,y; x.d=a; y.d=b;
   return(x.u==y.u);
  }
"""
PROGRAMME = LIRE_SERIES + r"""
double OnTester()
  {
   long meta[];
   if(!Lire("export_meta.bin",meta)) return(-1);
   const int K=ArraySize(meta)/4;
   long ecarts=0;
   for(int k=0;k<K;k++)
     {
      const string nom=IntegerToString(k)+".bin";
      double a[],r[],ligne[],x[];
      Serie S,T;
      const int n=(int)meta[4*k+1];
      if(!Lire("export_"+"s"+nom,a)) return(-1);
      Remplir(S,a,n,(int)meta[4*k]);
      if(!Lire("export_"+"t"+nom,a)) return(-1);
      Remplir(T,a,(int)meta[4*k+3],(int)meta[4*k+2]);
      ArrayResize(r,n*(NB_LIGNES+1)); ArrayResize(ligne,NB_LIGNES); ArrayResize(x,NB_VARIABLES);
      for(int j=0;j<n;j++)
        {
         CalculerLignes(S,j,T,ligne);
         for(int q=0;q<NB_LIGNES;q++) r[j*(NB_LIGNES+1)+q]=ligne[q];
         r[j*(NB_LIGNES+1)+NB_LIGNES]=(double)journees_connues(S,j,HISTORIQUE_JOURNEES);
        }
      if(!Ecrire("export_"+"r"+nom,r)) return(-1);
      ulong t0=GetMicrosecondCount();
      double somme=0.0;
      for(int j=0;j<n;j++)
        {
         CalculerVariables(S,j,T,x);
         for(int q=0;q<NB_VARIABLES;q++) if(!Pareil(x[q],r[j*(NB_LIGNES+1)+RANG_VARIABLES[q]])) ecarts++;
        }
      Print("EXPORT serie",k,"=",(double)(GetMicrosecondCount()-t0)/n);
     }
   Print("EXPORT ecarts_entre_les_deux_blocs=",ecarts);
   return(K);
  }
"""


def matrice(S: Serie) -> np.ndarray:
    return np.concatenate([getattr(S, k).astype(np.float64) for k in BRUTES])


def passer_mt5(nom: str, liste: dict, travail: Path):
    """Calcule toute la table dans MT5 sur chaque serie ; rend {serie: matrice (bougies, lignes + 1)} et les mesures du passage."""
    meta = np.array([[S.ind, len(S.t), T.ind, len(T.t)] for S, T in liste.values()], np.int64)
    entrees = {"meta": meta}
    for k, (S, T) in enumerate(liste.values()):
        entrees |= {f"s{k}": matrice(S), f"t{k}": matrice(T)}
    lus, comp, passe = mt5.faire(nom, generer.tout() + variables.mql5_essai() + PROGRAMME, entrees,
                                 {f"r{k}": np.float64 for k in range(len(liste))}, travail)
    mesures = {"build_mt5": passe["build"], "duree_mt5_s": passe["duree_s"], "compilation": comp["resultat"],
               "avertissements": comp["avertissements"], "ex5_octets": comp["ex5_octets"],
               "ecarts_entre_bloc_du_robot_et_bloc_d_essai": int(mt5.valeur(passe, "ecarts_entre_les_deux_blocs")),
               "us_par_bougie": {n: mt5.valeur(passe, f"serie{k}") for k, n in enumerate(liste)}}
    return {n: lus[f"r{k}"].reshape(-1, len(LIGNES) + 1) for k, n in enumerate(liste)}, mesures


def cumuler(total: dict, nom: str, mesure: dict, ou: str) -> None:
    """Additionne les comparaisons d'une meme variable sur plusieurs series ; garde le premier exemple de difference."""
    c = total.setdefault(nom, {"valeurs": 0, "differentes": 0, "identique": True})
    c["valeurs"] += mesure["valeurs"]
    c["differentes"] += mesure["differentes"]
    c["identique"] = c["identique"] and mesure["identique"]
    if "exemple" in mesure and "exemple" not in c:
        c["exemple"] = mesure["exemple"] | {"serie": ou}


def egalite(liste: dict, recu: dict):
    """Python contre MQL5, ligne par ligne de la table. Rend (comparaisons, part de valeurs presentes, serie par serie)."""
    juges, presentes, par_serie = {}, {n: 0 for n in LIGNES}, {}
    for nom, (S, T) in liste.items():
        py = variables.evaluer(S, T, noms=LIGNES)
        differentes = 0
        for q, ligne in enumerate(LIGNES):
            m = mt5.comparer(py[ligne], recu[nom][:, q])
            cumuler(juges, ligne, m, nom)
            presentes[ligne] += int((py[ligne] == py[ligne]).sum())
            differentes += m["differentes"]
        d, _ = variables.historique()
        connues = np.array([primitives.journees_connues(S, j, d) for j in range(len(S.t))], np.float64)
        cumuler(juges, "journees_connues", mt5.comparer(connues, recu[nom][:, -1]), nom)
        par_serie[nom] = {"bougies": len(S.t), "differentes": differentes}
    presentes["journees_connues"] = 1
    return juges, presentes, par_serie


# ----------------------------------------------------------------------------------------------------- contre-epreuves
# une par primitive : (texte de primitives.py, texte change). Beaucoup ne changent que le dernier bit du resultat.
MUTATIONS = {
    "moyenne": ("        s += S.c[i]\n    return propre(s / float(K))", "        s += S.c[i]\n    return propre(s * (1.0 / float(K)))"),
    "ecart_type": ("return propre(np.sqrt(s / float(K)))", "return propre(np.sqrt(s) / np.sqrt(float(K)))"),
    "score_z": ("propre((S.o[j] - moyenne(S, j, K)) / e) if e > 0.0 else 0.0", "propre((S.o[j] - moyenne(S, j, K)) / e) if e > 0.0 else 1.0"),
    "variation": ("ecart_log(S.o[j], S.c[j - 1 - k]) / (u * d)", "ecart_log(S.o[j], S.c[j - 1 - k]) / u / d"),
    "plus_haut": ("m = S.h[j - K]\n    for i in range(j - K + 1, j):", "m = S.h[j - K]\n    for i in range(j - K + 1, j - 1):"),
    "plus_bas": ("m = S.l[j - K]\n    for i in range(j - K + 1, j):", "m = S.l[j - K]\n    for i in range(j - K + 2, j):"),
    "place": ("propre((S.o[j] - b) / (a - b)) if a > b else 0.5", "propre((S.o[j] - b) / (a - b)) if a >= b else 0.5"),
    "largeur": ("ecart_log(a, b) / (u * np.sqrt(float(K)))", "ecart_log(a, b) / u / np.sqrt(float(K))"),
    "etendue_moyenne": ("propre(s / float(K) / (u * S.o[j]))", "propre(s / (float(K) * (u * S.o[j])))"),
    "compression": ("propre((a - b) / (c - d)) if c > d else 1.0", "propre((a - b) / (c - d)) if c > d else 0.0"),
    "expo_prix": ("e += k * (S.c[i] - e)", "e = k * S.c[i] + (1.0 - k) * e"),
    "pente": ("s += (float(q) - m) * (S.c[j - K + q] - c0)", "s += (float(q) - m) * S.c[j - K + q]"),
    "rang": ("elif x == v:", "elif x == v and i > j - K:"),
    "vol_realisee": ("if S.t[i] - S.t[i - 1] <= TROU_MAX_S and r == r:\n            s +=", "if r == r:\n            s +="),
    "vol_expo": ("if e > 0.0 and x > PLAFOND * e:", "if e > 0.0 and x > 2.0 * PLAFOND * e:"),
    "rapport_log": ("return propre(ecart_log(a, b))\n", "return propre(ecart_log(a, 1.0) - ecart_log(b, 1.0))\n"),
    "ouverture_bloc": ("return S.o[a] if a >= 0 else NAN", "return S.o[a + 1] if a >= 0 and a + 1 < j else NAN"),
    "haut_bloc": ("    for i in range(a, j):\n        m = S.h[i]", "    for i in range(a, j - 1):\n        m = S.h[i]"),
    "bas_bloc": ("    for i in range(a, j):\n        m = S.l[i]", "    for i in range(a + 1, j):\n        m = S.l[i]"),
    "moyenne_bloc": ("return propre(s / p) if p > 0.0 else S.o[j]", "return propre(s / p) if p > 1.0 else S.o[j]"),
    "unite_bloc": ("float(j - a if j > a else 1)", "float(j - a + 1)"),
    "distance": ("ecart_log(S.o[j], niveau) / u", "ecart_log(S.o[j], niveau) * (1.0 / u)"),
    "niveau_passe": ("return (x, y) if bloc == 2 else (y, e)", "return (x, y - 1) if bloc == 2 else (y, e - 1)"),
    "ecart_ouverture": ("avant = S.c[a - 1] if genre == 0", "avant = S.o[a - 1] if genre == 0"),
    "bruit": ("minute = horloge(S, j, genre) - 1", "minute = horloge(S, j, genre)"),
    "rapport_habitude": ("return propre(moyenne_colonne(S, j - 1, col, K) / (s / float(n)))", "return propre(moyenne_colonne(S, j - 1, col, K) * float(n) / s)"),
    "forme": ("if not a > b:\n        return 0.0", "if not a > b:\n        return 1.0"),
    "suite": ("return float(sens * (q - 1))", "return float(sens * q)"),
    "part_hausses": ("if S.c[i] > S.o[i]:", "if S.c[i] >= S.o[i]:"),
    "efficacite": ("propre((v if v >= 0.0 else -v) / s) if s > 0.0 else 0.0", "propre((v if v >= 0.0 else -v) / s) if s > 0.0 else 1.0"),
    "fausse_cassure": ("return propre(ecart_log(b, a) / u) if a < b and S.o[j] > b else 0.0", "return propre(ecart_log(b, a) / u) if a < b and S.o[j] >= b else 0.0"),
    "desequilibre": ("float(a - b) / float(a + b) if a + b > 0 else 0.0", "float(a - b) / float(a + b + 1)"),
    "cout": ("propre(moyenne_colonne(S, j - 1, 3, K) / (u * S.o[j]))", "propre(moyenne_colonne(S, j - 1, 3, K) / u / S.o[j])"),
    "minute_jour": ("return float(S.mj[j])", "return float(S.mj[j - 1] + 1)"),
    "minute_heure": ("return float(S.t[j] // 60 % 60)", "return float(S.t[j] // 60 % 59)"),
    "jour_de_semaine": ("heures.jour_semaine(S.jour[j])", "heures.jour_semaine(S.jour[j] + 1)"),
    "phase": ("return float(S.ph[j]) if S.ph[j] >= 0 else NAN", "return float(S.ph[j]) if S.ph[j] >= 1 else NAN"),
    "minute_de_seance": ("return float(S.ms[j]) if S.ph[j] == 1 else NAN", "return float(S.ms[j]) if S.ph[j] >= 1 else NAN"),
    "fenetre_courtier": ("float((f - S.t[j]) // 60)", "float((f - S.t[j]) // 60 - 1)"),
    "trou": ("float(m if m < 1000 else 1000)", "float(m if m < 999 else 999)"),
    "temps_perdu": ("float(m if m < 10000 else 10000)", "float(m if m <= 1000 else 1000)"),
    "autre_variation": ("    limite = S.t[j] - 60\n    p, prix = vue(T, limite)\n    return", "    limite = S.t[j]\n    p, prix = vue(T, limite)\n    return"),
    "avance_autre": ("if j > 0 else NAN, limite, k, K))", "if j > 0 else NAN, limite - 60, k, K))"),
    # regles communes
    "regle : age maximal d'une bougie connue": ("AGE_MAX = 10  ", "AGE_MAX = 11  "),
    "regle : trou maximal d'une variation": ("TROU_MAX_S = 180", "TROU_MAX_S = 240"),
    "regle : cloture provisoire du second indice": ("if T.tj[p] <= limite:", "if True:"),
    "regle : bougie du second indice qui n'existe pas encore": ("return p - 1, (T.c[p - 1] if p > 0 else NAN)", "return p, T.c[p]"),
    "regle : recul maximal": ("RECUL = 6  ", "RECUL = 1  "),
    "regle : premiere journee du tableau": ("    if a == 0:\n        return -1\n    if genre == 0:", "    if a < 0:\n        return -1\n    if genre == 0:"),
}


def contre_epreuves(liste: dict, recu: dict) -> dict:
    """Une operation changee du cote Python : combien de valeurs ne sont plus celles de MQL5 (il en faut au moins une)."""
    r = {}
    for nom, (avant, apres) in MUTATIONS.items():
        faux = mutation.module(primitives, avant, apres)
        lignes = [v.nom for v in TABLE if v.primitive == nom] or LIGNES
        r[nom] = {"valeurs_differentes": 0, "series_essayees": 0}
        for serie_, (S, T) in liste.items():
            py = variables.evaluer(S, T, noms=lignes, module=faux)
            r[nom]["series_essayees"] += 1
            r[nom]["valeurs_differentes"] += sum(mt5.comparer(py[n], recu[serie_][:, LIGNES.index(n)])["differentes"] for n in lignes)
            if r[nom]["valeurs_differentes"]:
                break
        for cle in [c for c in variables._boucles if c[0] == id(faux)]:
            del variables._boucles[cle]
    return r


# ----------------------------------------------------------------------------------------- depart a froid, avenir
def couper(S: Serie, a: int, b: int) -> Serie:
    """La serie telle qu'un robot l'aurait s'il n'avait recu que les bougies [a, b) : tout ce qui se deduit est recalcule."""
    return serie(S.ind, {k: getattr(S, k)[a:b] for k in BRUTES})


def instants(S: Serie, n: int, g) -> np.ndarray:
    """Instants d'essai : tires au sort, plus des premieres bougies de journee, de seance, d'apres-seance et d'apres un trou."""
    N = len(S.t)
    speciaux = [np.flatnonzero(np.diff(S.jour)) + 1, np.flatnonzero(np.diff(S.ph)) + 1, np.flatnonzero(np.diff(S.t) > 180) + 1]
    r = [g.integers(1, N, n)]
    for x in speciaux:
        if x.size:
            r += [g.choice(x, min(n // 6 + 1, x.size), replace=False), np.minimum(g.choice(x, min(n // 12 + 1, x.size), replace=False) + 1, N - 1)]
    return np.unique(np.concatenate(r))


def aux_instants(S: Serie, T: Serie, js: np.ndarray, pas: int = 100_000) -> dict:
    """Calcul d'un seul tenant (tableau entier), valeurs gardees aux instants js ; par morceaux de lignes, pour la memoire."""
    r = {n: np.empty(js.size) for n in NOMS}
    for a in range(0, len(S.t), pas):
        q = np.flatnonzero((js >= a) & (js < a + pas))
        if q.size:
            x = variables.evaluer(S, T, a, min(a + pas, len(S.t)))
            for n in NOMS:
                r[n][q] = x[n][js[q] - a]
    return r


def depart_a_froid(S: Serie, T: Serie, n: int, graine: int, entier: dict | None = None, js=None) -> dict:
    """Chaque variable, chaque instant : (1) meme valeur avec un tableau qui commence juste assez tot ; (2) une bougie de moins : meme
    valeur ou valeur manquante, jamais une autre ; (3) un depart quelconque plus tardif : de meme ; (4) table entiere, un seul depart."""
    g = np.random.default_rng([GRAINE, graine])
    js = instants(S, n, g) if js is None else js
    entier = aux_instants(S, T, js) if entier is None else entier
    juges = {}
    moins = {"meme_valeur": 0, "manquante": 0, "autre_valeur": 0}
    tardif = dict(moins)
    presentes = 0

    def meme(a, b):
        return bool(a != a and b != b) or np.float64(a).tobytes() == np.float64(b).tobytes()

    def noter(ou, x, vrai):
        ou["meme_valeur" if meme(x, vrai) else "manquante" if x != x else "autre_valeur"] += 1
    for q, j in enumerate(js):
        j = int(j)
        bT = int(np.searchsorted(T.t, S.t[j]))                     # le second indice n'a encore rien recu de la minute en cours
        for nom in NOMS:
            k = variables.depart(S, j, [nom])
            if k < 0:
                continue
            second = primitives.PRIMITIVES[PAR_NOM[nom].primitive][1]
            besoin = variables.historique([nom])[1]
            vrai = entier[nom][q]

            def calcul(debut, retrait=0):
                s = couper(S, debut, j + 1)
                t = couper(T, max(0, bT - besoin + retrait), bT) if second else None
                return variables.evaluer(s, t, j - debut, j - debut + 1, [nom])[nom][0]
            x = calcul(k)
            cumuler(juges, nom, {"valeurs": 1, "differentes": int(not meme(x, vrai)), "identique": meme(x, vrai)}, "")
            presentes += int(vrai == vrai)
            if k < j:
                noter(moins, calcul(k + 1, 1), vrai)
                noter(tardif, calcul(int(g.integers(k + 1, j + 1)), int(g.integers(0, besoin + 1))), vrai)
    return {"instants": int(js.size), "valeurs_presentes": presentes, "egalites": juges, "une_bougie_de_moins": moins, "depart_quelconque": tardif}


def abimer_avenir(S: Serie, j: int, g, limite: int | None = None) -> Serie:
    """Toutes les bougies apres j changees au hasard (heures comprises), et de la bougie j tout sauf l'heure et l'ouverture.
    limite (second indice) : toutes les bougies commencees a partir de cette heure sont changees ; et la derniere bougie d'avant, si son dernier
    tick n'est juge qu'a partir de cette heure : tout y change, sauf sa cloture provisoire."""
    b = {k: getattr(S, k).copy() for k in BRUTES}
    n = len(S.t)
    a = j + 1 if limite is None else int(np.searchsorted(S.t, limite))
    m = n - a
    if m > 0:
        ancre = b["t"][a - 1] if a > 0 else limite - 60
        if limite is not None:
            ancre = max(ancre, limite - 60)
        b["t"][a:] = ancre + 60 * np.cumsum(g.integers(1, 40, m))
        b["o"][a:] = g.uniform(1, 1e5, m)
    debut = a - 1 if limite is None else a
    m = n - debut
    for k in ("h", "l", "c", "sm", "sx", "sd", "cp"):
        b[k][debut:] = g.uniform(1, 1e5, m)
    for k in ("n", "hau", "bai"):
        b[k][debut:] = g.integers(0, 1000, m)
    b["tj"][debut:] = b["t"][debut:] + 60 * g.integers(0, 3, m)
    if limite is not None and a > 0 and b["tj"][a - 1] >= limite:
        for k in ("o", "h", "l", "c", "sm", "sx", "sd"):
            b[k][a - 1] = g.uniform(1, 1e5)
        for k in ("n", "hau", "bai"):
            b[k][a - 1] = g.integers(0, 1000)
        b["tj"][a - 1] = limite + 60 * int(g.integers(0, 1000))
    return serie(S.ind, b)


def avenir(S: Serie, T: Serie, n: int, graine: int, module=primitives, noms=None) -> dict:
    """Les bougies posterieures a l'instant de decision sont changees au hasard : aucune variable ne doit bouger. Aux instants tires au sort
    s'ajoutent des instants ou la derniere bougie du second indice est encore provisoire."""
    g = np.random.default_rng([GRAINE, 7, graine])
    juges = {}
    p = np.searchsorted(T.t, S.t) - 1
    attente = np.flatnonzero((p >= 0) & (T.tj[np.maximum(p, 0)] >= S.t)) if len(T.t) else np.zeros(0, np.int64)
    choix = g.choice(attente, min(n // 3 + 1, attente.size), replace=False) if attente.size else attente
    for j in np.unique(np.concatenate([instants(S, n, g), choix])):
        j = int(j)
        avant = variables.evaluer(S, T, j, j + 1, noms, module)
        apres = variables.evaluer(abimer_avenir(S, j, g), abimer_avenir(T, 0, g, int(S.t[j])), j, j + 1, noms, module)
        for nom, x in avant.items():
            cumuler(juges, nom, mt5.comparer(x, apres[nom]), f"bougie {j}")
    return juges


# lectures de l'avenir fabriquees expres : l'essai doit les voir
TRICHES = {"moyenne qui compte la bougie en cours": ("score_z20", "    for i in range(j - K, j):\n        s += S.c[i]\n", "    for i in range(j - K + 1, j + 1):\n        s += S.c[i]\n"),
           "second indice lu avec un tick que l'avenir a juge": ("autre5", *MUTATIONS["regle : cloture provisoire du second indice"]),
           "second indice lu dans la minute en cours": ("autre5", MUTATIONS["autre_variation"][0], MUTATIONS["autre_variation"][1]),
           "plus haut de la seance, bougie en cours comprise": ("d_haut_seance", "    for i in range(a, j):\n        m = S.h[i]", "    for i in range(a, j + 1):\n        m = S.h[i]")}


def triches_vues(S: Serie, T: Serie, n: int) -> dict:
    r = {}
    for k, (nom, (variable, avant, apres)) in enumerate(TRICHES.items()):
        r[nom] = avenir(S, T, n, 100 + k, mutation.module(primitives, avant, apres), [variable])[variable]["differentes"]
    return r


# ------------------------------------------------------------------------------------------- variables d'aujourd'hui
def contre_aujourd_hui(S: Serie, T: Serie, sym: str) -> dict:
    """Les variables de labo/banc/indicateurs.py sur les memes bougies : celles dites « meme » doivent rendre les memes nombres (a l'arrondi
    float32 pres) ; pour les autres, la correlation dit combien elles ont bouge. Une variable absente de la table est une erreur."""
    from labo.banc import indicateurs
    b = {k: getattr(S, k) for k in ("t", "o", "h", "l", "c")}
    X = indicateurs.calculer(sym, b, S.sm / 2)["X"]
    neuf, r = variables.evaluer(S, T), {}
    for i, ancien in enumerate(indicateurs.NOMS):
        nom = variables.REMPLACEES.get(ancien, ancien)
        x, y = X[:, i].astype(np.float64), neuf[nom]
        ok = np.isfinite(x) & (y == y)
        ok[:5000] = False                                          # aujourd'hui : volatilites encore en mise en route
        v, x, y = PAR_NOM[nom], x[ok], y[ok]
        r[ancien] = {"nom": nom, "origine": v.origine, "raison": v.raison, "comparees": int(ok.sum()),
                     "ecart_max": float(np.abs(x - y).max()), "correlation": round(float(np.corrcoef(x, y)[0, 1]), 4)}
    return r


# ---------------------------------------------------------------------------------------------------- table mal ecrite
_V = variables.Variable
LIGNES_INTERDITES = {
    "nom deja pris": _V("z0", "trou"), "nom avec un espace": _V("ma var", "trou"), "nom accentue": _V("ete_\u00e9", "trou"), "nom qui commence par un chiffre": _V("1a", "trou"),
    "primitive inconnue": _V("a", "rien"), "fenetre nulle, moyenne": _V("a", "moyenne", (0,)), "fenetre nulle, plus haut": _V("a", "plus_haut", (0,)),
    "fenetre nulle, place": _V("a", "place", (0,)), "fenetre negative, plus bas": _V("a", "plus_bas", (-5,)), "variation d'avance": _V("a", "variation", (-1,), ("u45",)),
    "second indice d'avance": _V("a", "autre_variation", (0, 120)), "pente sur une bougie": _V("a", "pente", (1,), ("u45",)),
    "fenetre demesuree": _V("a", "expo_prix", (300_000_000,)), "argument a virgule": _V("a", "moyenne", (2.5,)), "argument vrai ou faux": _V("a", "moyenne", (True,)),
    "argument manquant": _V("a", "compression", (5,)), "argument en trop": _V("a", "moyenne", (5, 6)), "code inconnu, forme": _V("a", "forme", (5, 7)),
    "code inconnu, rang": _V("a", "rang", (9, 20)), "code inconnu, niveau": _V("a", "niveau_passe", (5, 0)), "unite manquante": _V("a", "variation", (5,)),
    "unite inconnue": _V("a", "variation", (5,), ("u46",)), "unite nulle": _V("a", "variation", (5,), (0.0,)), "unite infinie": _V("a", "variation", (5,), (float("inf"),))}


def table_refusee() -> dict:
    """Chaque ligne interdite, ajoutee a la vraie table, doit etre refusee. Les listes d'arguments permis doivent suivre les fonctions."""
    import inspect
    r = {}
    for nom, ligne in LIGNES_INTERDITES.items():
        try:
            variables.verifier([*TABLE, ligne])
            r[nom] = "ACCEPTEE"
        except ValueError as e:
            r[nom] = f"refusee : {e}"
    for nom, (nb, second, _) in primitives.PRIMITIVES.items():
        n = len(inspect.signature(getattr(primitives, nom).py_func).parameters) - 2 - nb - int(second)
        if n != len(primitives.ARGUMENTS[nom]):
            r[f"arguments declares de {nom}"] = f"{len(primitives.ARGUMENTS[nom])} au lieu de {n}"
    return r


# -------------------------------------------------------------------------------------------------------------- essai
def lancer(travail: Path, n_froid: int = 120, n_avenir: int = 150) -> dict:
    manquent = set(primitives.PRIMITIVES) - set(MUTATIONS) | set(primitives.PRIMITIVES) - {v.primitive for v in TABLE}
    if manquent:
        raise ValueError(f"primitives sans ligne dans la table ou sans contre-epreuve : {sorted(manquent)}")
    liste = series.toutes()
    recu, mesures = passer_mt5("socle_variables", liste, travail)
    juges, presentes, par_serie = egalite(liste, recu)
    res = {"graines": {"series": series.GRAINE, "instants": GRAINE}, "variables": len(NOMS), "lignes_de_la_table": len(TABLE),
           "primitives": len(primitives.PRIMITIVES), "historique_journees_bougies": variables.historique(), "mt5": mesures, "series": par_serie,
           "egalites": juges, "valeurs_presentes": presentes, "table_refusee": table_refusee(), "contre_epreuves": contre_epreuves(liste, recu)}
    res["aujourd_hui"] = contre_aujourd_hui(*liste["hasard USTEC 2024-02-20"], "USTEC")
    del recu
    froid, futur = {}, {}
    for k, nom in enumerate(("hasard USTEC 2024-02-20", "hasard DE30 2023-10-10", "hasard AUS200 2021-09-20", "peu de ticks UK100", "zeros")):
        S, T = liste[nom]
        froid[nom] = depart_a_froid(S, T, n_froid, k)
        for v, c in avenir(S, T, n_avenir, k).items():
            cumuler(futur, v, c, nom)
    res["depart_a_froid"], res["avenir"] = froid, {"egalites": futur, "triches_vues": triches_vues(*liste["hasard USTEC 2024-02-20"], n_avenir)}
    return res
