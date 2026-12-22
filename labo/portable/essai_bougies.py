"""Point 2 : les bougies. Sur de vrais ticks (zone de recherche) : laboratoire = Python portable = MQL5, puis la chaine complete du robot
(ticks -> bougies -> variables, tick par tick dans MT5) contre le laboratoire. Sur des ticks fabriques : cas difficiles.

Les vrais ticks ne passent que par labo/donnees/acces.py ; les fichiers donnes a MT5 sont effaces apres chaque passage (lanceur mt5.py)."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from labo.experiences.export_modele import mt5

from . import bougies, generer, mutation, variables
from .essai_variables import cumuler
from .heures import numero
from .primitives import BRUTES, serie

GRAINE = 20270102
ECHELLE = 100.0
# trois indices, deux mois chacun, zone de recherche ; second indice : celui dont les variables « autre » se servent. Mois choisis parce
# qu'ils sont difficiles : doublons et forte agitation (USTEC), changements d'heure decales (DE30), pics retires par le laboratoire (AUS200)
VRAIS = (("USTEC", ((2024, 7), (2024, 8)), "US500"), ("DE30", ((2023, 10), (2023, 11)), "USTEC"), ("AUS200", ((2020, 3), (2020, 4)), "US500"))
COLONNES_BOUGIES = 11

PROGRAMME = r"""
double OnTester()
  {
   long meta[],tms[];
   long tms2[];
   double bid[],ask[],bid2[],ask2[],bougies[],x[],r[],decisions[];
   Serie S,T;
   if(!Lire("export_meta.bin",meta) || !Lire("export_tms.bin",tms) || !Lire("export_bid.bin",bid) || !Lire("export_ask.bin",ask)
      || !Lire("export_tms2.bin",tms2) || !Lire("export_bid2.bin",bid2) || !Lire("export_ask2.bin",ask2)) return(-1);
   S.ind=(int)meta[0];
   T.ind=(int)meta[2];
   const bool avec=(meta[1]!=0);
   Constructeur C,C2;
   C.Vider(100.0);
   C2.Vider(100.0);
   int n2=0,i2=0;                                   // second indice : bougies finies, ticks deja lus
   ArrayResize(x,NB_VARIABLES);
   int nb=0,nd=0;
   const ulong t0=GetMicrosecondCount();
   ulong calcul=0;
   for(int i=0;i<ArraySize(tms);i++)
     {
      Bougie f;
      bool finie;
      long debut;
      double ouverture;
      const bool decision=C.Tick(tms[i],bid[i],ask[i],finie,f,debut,ouverture);
      if(finie) { SerieTaille(S,nb+1); Poser(S,nb,f); nb++; }
      if(!decision) continue;
      ArrayResize(decisions,3*(nd+1),300000);
      decisions[3*nd]=(double)debut;
      decisions[3*nd+1]=ouverture;
      decisions[3*nd+2]=(double)tms[i];
      if(avec)
        {
         SerieTaille(S,nb+1);                       // la bougie qui s'ouvre : heure et ouverture seulement
         Bougie v;
         v.t=debut; v.n=0; v.hau=0; v.bai=0; v.o=ouverture; v.h=0.0; v.l=0.0; v.c=0.0; v.sm=0.0; v.sx=0.0; v.sd=0.0;
         Poser(S,nb,v);
         while(i2<ArraySize(tms2) && tms2[i2]<debut*1000)      // second indice : tous ses ticks d'avant la minute qui s'ouvre, rien d'apres
           {
            Bougie g;
            long d2;
            double o2;
            C2.Tick(tms2[i2],bid2[i2],ask2[i2],finie,g,d2,o2);
            if(finie) { SerieTaille(T,n2+1); Poser(T,n2,g); n2++; }
            i2++;
           }
         Bougie w;
         SerieTaille(T,n2);
         if(C2.Apercu(w)) { SerieTaille(T,n2+1); Poser(T,n2,w); }
         const ulong t1=GetMicrosecondCount();
         CalculerVariables(S,nb,T,x);
         calcul+=GetMicrosecondCount()-t1;
         ArrayResize(r,(nd+1)*NB_VARIABLES,5000000);
         for(int q=0;q<NB_VARIABLES;q++) r[nd*NB_VARIABLES+q]=x[q];
        }
      nd++;
     }
   Bougie f;
   if(C.Fermer(f)) { SerieTaille(S,nb+1); Poser(S,nb,f); nb++; }
   ArrayResize(bougies,11*nb);
   for(int i=0;i<nb;i++)
     {
      bougies[i]=(double)S.t[i]; bougies[nb+i]=S.o[i]; bougies[2*nb+i]=S.h[i]; bougies[3*nb+i]=S.l[i]; bougies[4*nb+i]=S.c[i];
      bougies[5*nb+i]=(double)S.n[i]; bougies[6*nb+i]=(double)S.hau[i]; bougies[7*nb+i]=(double)S.bai[i];
      bougies[8*nb+i]=S.sm[i]; bougies[9*nb+i]=S.sx[i]; bougies[10*nb+i]=S.sd[i];
     }
   long comptes[5];
   comptes[0]=C.doublons; comptes[1]=C.spreads_invalides; comptes[2]=C.pics; comptes[3]=C.desordre; comptes[4]=C.decisions_retardees;
   if(!avec) { ArrayResize(r,1); r[0]=0.0; }
   if(!Ecrire("export_bougies.bin",bougies) || !Ecrire("export_decisions.bin",decisions) || !Ecrire("export_comptes.bin",comptes)
      || !Ecrire("export_x.bin",r)) return(-1);
   Print("EXPORT us_par_bougie=",(nd>0) ? (double)calcul/nd : 0.0," us_par_tick=",(double)(GetMicrosecondCount()-t0-calcul)/MathMax(1,ArraySize(tms)));
   return(nb);
  }
void Poser(Serie &S,const int i,const Bougie &f)
  {
   S.t[i]=f.t; S.o[i]=f.o; S.h[i]=f.h; S.l[i]=f.l; S.c[i]=f.c; S.n[i]=f.n; S.hau[i]=f.hau; S.bai[i]=f.bai;
   S.sm[i]=f.sm; S.sx[i]=f.sx; S.sd[i]=f.sd;
   SerieDeduire(S,i);
  }
"""


def passer_mt5(nom, ticks, ind, seconds, ind2, avec: bool, travail: Path):
    """ticks, seconds : (heures en ms, bid, ask) de l'indice et du second indice. avec : calculer aussi toutes les variables."""
    entrees = {"meta": np.array([ind, int(avec), ind2], np.int64)}
    entrees |= dict(zip(("tms", "bid", "ask", "tms2", "bid2", "ask2"), (*ticks, *seconds)))
    lus, comp, passe = mt5.faire(nom, generer.tout() + PROGRAMME, entrees,
                                 {"bougies": np.float64, "decisions": np.float64, "comptes": np.int64, "x": np.float64}, travail)
    b = lus["bougies"].reshape(COLONNES_BOUGIES, -1)
    d = lus["decisions"].reshape(-1, 3)
    return ({k: b[i] for i, k in enumerate(BRUTES)}, {"t": d[:, 0], "o": d[:, 1], "ms": d[:, 2]}, dict(zip(bougies.COMPTES, map(int, lus["comptes"]))),
            lus["x"].reshape(-1, len(variables.NOMS)) if avec else None,
            {"build_mt5": passe["build"], "duree_mt5_s": passe["duree_s"], "avertissements": comp["avertissements"],
             "us_par_bougie_table_entiere": mt5.valeur(passe, "us_par_bougie"), "us_par_tick": mt5.valeur(passe, "us_par_tick")})


def comparer_bougies(a: dict, b: dict, colonnes=BRUTES) -> dict:
    """Colonne par colonne, au bit pres ; un nombre de bougies different est une difference partout."""
    if len(a["t"]) != len(b["t"]):
        return {k: {"valeurs": max(len(a["t"]), len(b["t"])), "differentes": max(len(a["t"]), len(b["t"])), "identique": False,
                    "nombres_de_bougies": [len(a["t"]), len(b["t"])]} for k in colonnes}
    return {k: mt5.comparer(np.asarray(a[k], np.float64), np.asarray(b[k], np.float64)) for k in colonnes}


def details_autrement(t, bid, ask) -> dict:
    """Seconde ecriture, vectorisee, des colonnes que le laboratoire n'a pas (hausses, baisses, spreads), avec le filtre du laboratoire."""
    from labo.donnees.convertir import _filtrer
    garde = _filtrer(t, bid, ask, bougies.SEUIL_PIC)[0]
    t, b, a = t[garde], np.round(bid[garde] * ECHELLE).astype(np.int64), np.round(ask[garde] * ECHELLE).astype(np.int64)
    k = t // 60000
    deb = np.flatnonzero(np.concatenate([[True], np.diff(k) != 0]))
    m, sp = a + b, a - b
    d = np.concatenate([[0], np.diff(m)])
    d[deb] = 0
    n = np.diff(np.concatenate([deb, [k.size]]))
    return {"t": k[deb] * 60, "n": n, "hau": np.add.reduceat(d > 0, deb, dtype=np.int64), "bai": np.add.reduceat(d < 0, deb, dtype=np.int64),
            "sm": np.add.reduceat(sp, deb) / (n * ECHELLE), "sx": np.maximum.reduceat(sp, deb) / ECHELLE, "sd": sp[deb + n - 1] / ECHELLE}


def lire_ticks(sym: str, mois: tuple) -> list:
    from labo.donnees import acces
    return [acces.lire_ticks(sym, y, m, "socle portable : ticks")[:3] for y, m in mois]


def juger_decisions(labo: dict, dec: dict, t):
    """Chaque decision du robot doit etre une bougie du laboratoire, a la meme ouverture. Ce qui reste different, et qui est compte : les
    decisions retardees d'un tick, et les bougies du laboratoire sans decision du robot."""
    i = np.searchsorted(labo["t"], dec["t"])
    i[i == len(labo["t"])] = 0
    bon = (labo["t"][i] == dec["t"]) & (labo["o"][i] == dec["o"])
    premier = t[np.searchsorted(t, dec["t"] * 1000)]                       # premier tick recu dans la minute
    retard = dec["ms"] - premier
    r = {"decisions": int(dec["t"].size), "bougies_sans_decision": int(len(labo["t"]) - np.unique(dec["t"][bon]).size),
         "retard_le_plus_grand_ms": int(retard.max()), "decisions_plus_d_une_seconde_apres_le_premier_tick": int((retard > 1000).sum())}
    return {"valeurs": int(bon.size), "differentes": int((~bon).sum()), "identique": bool(bon.all())}, r, i, bon


def vrai_indice(sym: str, mois: tuple, autre: str, travail: Path) -> dict:
    from labo import barres
    from labo.donnees import acces
    debut = "{:04d}-{:02d}-01".format(*mois[0])
    y, m = mois[-1]
    fin = f"{y + (m == 12):04d}-{m % 12 + 1:02d}-01"
    labo = barres.bougies_m1(acces.charger_milieu(sym, debut, fin, "socle portable : bougies de reference"))
    labo = {"t": labo["t"], "o": labo["o"], "h": labo["h"], "l": labo["l"], "c": labo["c"], "n": labo["nt"]}
    ticks = lire_ticks(sym, mois)
    autrement = [details_autrement(*x) for x in ticks]
    par_mois = [bougies.depuis_ticks(*x, ECHELLE)[0] for x in ticks]
    t, bid, ask = (np.concatenate([x[i] for x in ticks]) for i in range(3))
    del ticks
    py, dec, comptes = bougies.depuis_ticks(t, bid, ask, ECHELLE)
    seconds = tuple(np.concatenate(x) for x in zip(*lire_ticks(autre, mois)))
    T = serie(numero(autre), bougies.depuis_ticks(*seconds, ECHELLE)[0])
    mq, dmq, cmq, x, mesures = passer_mt5(f"socle_{sym}", (t, bid, ask), numero(sym), seconds, numero(autre), True, travail)
    n_seconds = int(seconds[0].size)
    del seconds
    autrement = {k: np.concatenate([a[k] for a in autrement]) for k in autrement[0]}
    juges = {f"laboratoire contre Python, {k}": v for k, v in comparer_bougies(labo, py, ("t", "o", "h", "l", "c", "n")).items()}
    juges |= {f"laboratoire contre Python mois par mois, {k}": v
              for k, v in comparer_bougies(labo, bougies.assembler(par_mois), ("t", "o", "h", "l", "c", "n")).items()}
    juges |= {f"seconde ecriture contre Python, {k}": v for k, v in comparer_bougies(autrement, py, ("t", "n", "hau", "bai", "sm", "sx", "sd")).items()}
    juges |= {f"Python contre MQL5, {k}": v for k, v in comparer_bougies(py, mq).items()}
    juges |= {f"Python contre MQL5, decision {k}": mt5.comparer(np.asarray(dec[k], np.float64), dmq[k]) for k in ("t", "o", "ms")}
    juges["Python contre MQL5, comptes"] = {"valeurs": len(comptes), "differentes": sum(comptes[k] != cmq[k] for k in comptes), "identique": comptes == cmq}
    juges["decision du robot = ouverture de la bougie du laboratoire"], ecarts, i, bon = juger_decisions(labo, dec, t)
    # la chaine complete : ce que le robot calcule tick par tick contre ce que le laboratoire calcule d'un bloc
    S = serie(numero(sym), py)
    col = variables.evaluer(S, T)
    chaine = {}
    for q, nom in enumerate(variables.NOMS):
        cumuler(chaine, nom, mt5.comparer(col[nom][i[bon]], x[bon][:, q]), sym)
    h_vrai, b_vrai = plus_haut_au_tick(t, bid, ask)
    memes = len(h_vrai) == len(py["t"])
    return {"indice": sym, "mois": [f"{y}-{m:02d}" for y, m in mois], "second_indice": autre, "ticks": int(t.size), "ticks_second_indice": n_seconds, "bougies": len(py["t"]), "comptes": comptes,
            "mt5": mesures, "egalites": juges, "chaine_complete": chaine,
            "valeurs_presentes": {n: int((c == c).sum()) for n, c in col.items()}, "decision": ecarts,
            "bougies_dont_le_haut_ou_le_bas_n_est_pas_celui_du_milieu_au_tick": int(((h_vrai != py["h"]) | (b_vrai != py["l"])).sum()) if memes else None,
            "ecart_max_points": float(np.maximum(py["h"] - h_vrai, b_vrai - py["l"]).max()) if memes else None}


def plus_haut_au_tick(t, bid, ask):
    """Vrai plus haut et plus bas du prix milieu, tick par tick : pour mesurer l'effet de la couche d'une seconde du laboratoire."""
    from labo.donnees.convertir import _filtrer
    garde = _filtrer(t, bid, ask, bougies.SEUIL_PIC)[0]
    k = t[garde] // 60000
    m = np.round(bid[garde] * ECHELLE).astype(np.int64) + np.round(ask[garde] * ECHELLE).astype(np.int64)
    deb = np.flatnonzero(np.concatenate([[True], np.diff(k) != 0]))
    return np.maximum.reduceat(m, deb) / (2 * ECHELLE), np.minimum.reduceat(m, deb) / (2 * ECHELLE)


# ------------------------------------------------------------------------------------------------------ ticks fabriques
def ticks_fabriques(n: int = 400_000):
    """Beaucoup de doublons, de spreads nuls ou negatifs, de pics (isoles, doubles, a cheval sur deux minutes), de trous et d'egalites."""
    g = np.random.default_rng(GRAINE)
    pas = np.where(g.random(n) < 0.35, 0, np.floor(g.exponential(700, n))).astype(np.int64)
    pas[g.random(n) < 0.002] += 200_000
    t = 1_709_510_400_000 + np.cumsum(pas)
    m = 17000.0 + np.cumsum(np.round(g.standard_normal(n) * (g.random(n) < 0.6) * 0.5, 2))
    bid = np.round(m, 2)
    ask = np.round(bid + np.round(0.5 + g.exponential(0.5, n), 2), 2)
    pic = np.flatnonzero(g.random(n) < 0.004)
    t[pic[0]:] += 80_000 * np.cumsum(np.isin(np.arange(pic[0], n), pic[g.random(pic.size) < 0.2]))      # silences de 80 s juste avant un pic
    for i in pic:
        k = 1 + int(g.random() < 0.3)
        saut = g.choice([-1, 1]) * g.uniform(0.0029, 0.02)
        if g.random() < 0.3 and i + 1 < n:                                # le tick d'apres ne revient qu'en partie
            bid[i + 1] = np.round(bid[i + 1] * (1 + 0.35 * saut), 2)
            ask[i + 1] = np.round(bid[i + 1] + 1.0, 2)
            k = 1
        bid[i:i + k] = np.round(bid[i:i + k] * (1 + saut), 2)
        ask[i:i + k] = np.round(bid[i:i + k] + 1.0, 2)
    minutes = np.flatnonzero(np.diff(t // 60000) != 0) + 1                # pics poses sur le premier tick d'une minute
    choix = minutes[g.random(minutes.size) < 0.05]
    bid[choix] = np.round(bid[choix] * 1.01, 2)
    ask[choix] = np.round(bid[choix] + 1.0, 2)
    x = g.random(n)
    ask = np.where(x < 0.003, bid, np.where(x < 0.005, bid - 0.5, ask))
    bid[x > 0.9995] = 0.0
    for i in np.flatnonzero(g.random(n) < 0.02):                          # doublons exacts, parfois triples
        k = 1 + int(g.random() < 0.4)
        t[i:i + k + 1], bid[i:i + k + 1], ask[i:i + k + 1] = t[i], bid[i], ask[i]
    return np.maximum.accumulate(t), bid, ask


def reference_fabriquee(t, bid, ask) -> dict:
    """Le chemin du laboratoire (filtre, couche d'une seconde, bougies) sur des ticks fabriques, sans passer par un fichier."""
    from labo import barres
    from labo.donnees.convertir import _barres_s1, _filtrer
    garde = _filtrer(t, bid, ask, bougies.SEUIL_PIC)[0]
    sec, bo, bh, bl, bc, ao, ah, al, ac, n, _ = _barres_s1(t[garde], bid[garde], ask[garde], ECHELLE)
    e = 2.0 * ECHELLE
    m = {"sec": sec, "n": n} | {k: (x.astype(np.float64) + y) / e for k, x, y in (("mo", bo, ao), ("mh", bh, ah), ("ml", bl, al), ("mc", bc, ac))}
    b = barres.bougies_m1(m)
    return {"t": b["t"], "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "n": b["nt"]}


MUTATIONS = {"plus haut du milieu au tick (pas celui de la seconde)": ("                    bh = b if b > bh else bh\n                    ah = a if a > ah else ah",
                                                                      "                    bh, ah = (b, a) if a + b > bh + ah else (bh, ah)"),
             "doublon garde": ("                garde = False\n            a_brut", "                garde = garde\n            a_brut"),
             "retour du pic juge deux fois plus large": ("and d02 < 0.25 * (d1 if d1 < d2 else d2)", "and d02 < 0.5 * (d1 if d1 < d2 else d2)"),
             "pic juge sur 60 s": ("PIC_MAX_MS = 120000", "PIC_MAX_MS = 60000"),
             "spread nul accepte": ("garde = ask[i] > bid[i] and", "garde = ask[i] >= bid[i] and"),
             "prix entier coupe au lieu d'arrondi": ("b = int(math.floor(ab * echelle + 0.5)) ", "b = int(math.floor(ab * echelle)) "),
             "premier tick compare a la bougie d'avant": ("                if n > 0:\n", "                if n > 0 or sc > 0:\n"),
             "spread moyen en deux divisions": ("som / (n * echelle)", "som / n / echelle"),
             "decision prise sur un tick suspect": ("                if not suspect:", "                if True:"),
             "tick suspect juge au double du seuil": ("- pm) / pm > SEUIL_PIC", "- pm) / pm > 2 * SEUIL_PIC"),
             "minute comptee en temps ecoule": ("t[i] // 60000 if valable", "(t[i] - 1) // 60000 if valable")}


def depart_quelconque(t, bid, ask, entier: dict, n: int = 400) -> dict:
    """Le robot commence a recevoir les ticks n'importe ou : a partir de quelle bougie retrouve-t-il celles du laboratoire ? La premiere est
    incomplete ; la deuxieme peut dependre d'un tick recu avant le depart (jugement d'un pic) ; les suivantes doivent etre identiques."""
    g = np.random.default_rng([GRAINE, 1])
    deuxieme, suite = 0, {"valeurs": 0, "differentes": 0, "identique": True}
    for i in g.integers(0, t.size - 1000, n):
        fin = min(t.size, int(i) + 20_000)
        b = bougies.depuis_ticks(t[i:fin], bid[i:fin], ask[i:fin], ECHELLE, fermer=False)[0]
        if len(b["t"]) < 3:
            continue
        a = int(np.searchsorted(entier["t"], b["t"][0]))
        k = len(b["t"])
        meme = np.ones(k, bool)
        for c in BRUTES:
            x = np.zeros(k, entier[c].dtype)
            x[:max(0, len(entier[c][a:a + k]))] = entier[c][a:a + k]
            meme &= x == b[c]
        deuxieme += int(not meme[1])
        suite["valeurs"] += k - 2
        suite["differentes"] += int((~meme[2:]).sum())
    suite["identique"] = suite["differentes"] == 0
    return {"departs": n, "deuxieme_bougie_differente": deuxieme, "a_partir_de_la_troisieme": suite}


def frequence_des_pics() -> dict:
    """Ce que le filtre du laboratoire a retire sur toute la zone de recherche, d'apres les fiches de qualite des mois (comptes seulement)."""
    from labo.donnees import acces
    r = {}
    for sym in acces.symboles():
        n = {"mois": 0, "ticks_gardes": 0, "pics_retires": 0, "doublons_exacts": 0, "spread_invalide": 0, "echelles": []}
        for y in range(2019, 2026):
            for m in range(1, 13 if y < 2025 else 12):
                f = acces.meta_mois(sym, y, m)
                if f and not f.get("vide"):
                    n["mois"] += 1
                    for k in ("ticks_gardes", "pics_retires", "doublons_exacts", "spread_invalide"):
                        n[k] += int(f[k])
                    n["echelles"] = sorted({*n["echelles"], f["echelle"]})
        r[sym] = n
    return r


def fabriques(travail: Path) -> dict:
    t, bid, ask = ticks_fabriques()
    py, dec, comptes = bougies.depuis_ticks(t, bid, ask, ECHELLE)
    mq, dmq, cmq, _, mesures = passer_mt5("socle_ticks", (t, bid, ask), 0, (t[:1], bid[:1], ask[:1]), 1, False, travail)
    ref = reference_fabriquee(t, bid, ask)
    juges = {f"laboratoire contre Python, {k}": v for k, v in comparer_bougies(ref, py, ("t", "o", "h", "l", "c", "n")).items()}
    juges["decision du robot = ouverture de la bougie du laboratoire"], ecarts, _, _ = juger_decisions(ref, dec, t)
    juges |= {f"seconde ecriture contre Python, {k}": v for k, v in comparer_bougies(details_autrement(t, bid, ask), py, ("t", "n", "hau", "bai", "sm", "sx", "sd")).items()}
    juges |= {f"Python contre MQL5, {k}": v for k, v in comparer_bougies(py, mq).items()}
    juges |= {f"Python contre MQL5, decision {k}": mt5.comparer(np.asarray(dec[k], np.float64), dmq[k]) for k in ("t", "o", "ms")}
    juges["Python contre MQL5, comptes"] = {"valeurs": len(comptes), "differentes": sum(comptes[k] != cmq[k] for k in comptes), "identique": comptes == cmq}
    vus = {}
    for nom, (avant, apres) in MUTATIONS.items():
        faux = mutation.module(bougies, avant, apres)
        b, d, _ = faux.depuis_ticks(t, bid, ask, ECHELLE)
        vus[nom] = sum(m["differentes"] for m in comparer_bougies(b, mq).values())
        vus[nom] += sum(mt5.comparer(np.asarray(d[k], np.float64), dmq[k])["differentes"] for k in d) if len(d["t"]) == len(dmq["t"]) else abs(len(d["t"]) - len(dmq["t"]))
    return {"graine": GRAINE, "ticks": int(t.size), "bougies": len(py["t"]), "comptes": comptes, "mt5": mesures, "decision": ecarts, "egalites": juges, "contre_epreuves": vus,
            "depart_quelconque": depart_quelconque(t, bid, ask, py)}


def lancer_vrais(travail: Path) -> dict:
    return {sym: vrai_indice(sym, mois, autre, travail) for sym, mois, autre in VRAIS}
