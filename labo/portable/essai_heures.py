"""Point 1 : les heures. Chaque minute de 2019 a 2027, 14 indices : laboratoire = Python portable = MQL5 (vrai MT5).

En plus : des secondes quelconques tirees au sort de 2017 a 2032 (hors du calendrier embarque compris) et les secondes autour de
chaque changement d'heure. Chaque reponse tient dans un entier de 64 bits (emballage sans perte), pour comparer sans rien resumer."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from labo import couts, horaires
from labo.experiences.export_modele import mt5
from outils import temps

from . import generer, heures

GRAINE = 20261230
D, F = temps.secondes_depuis_date("2019-01-01"), temps.secondes_depuis_date("2028-01-01")

PROGRAMME = r"""
long Commun(const long t)
  {
   const long l=t+decalage_ny(t);
   return((long)ete_us(t)|(journee(t)<<1)|(seconde_journee(t)<<20)|(jour_semaine(journee(t))<<40)|((((l/JOUR)+3)%7)<<44)
          |((decalage_regle(t+25200+decalage_ny(t))/3600)<<48)|((long)calendrier_valide(t)<<52)
          |((long)ete_ue(t)<<53)|((long)ete_sydney(t)<<54));
  }
long ParIndice(const int k,const long t)
  {
   long d,f;
   const long e=fenetre(k,t,d,f);
   return((e+1)|((phase_seance(k,t)+1)<<2)|((minute_seance(k,t)+200000)<<4)|((d<0 ? 0 : t-d+1)<<24)|((f<0 ? 0 : f-t)<<44));
  }
double OnTester()
  {
   long t[],r[];
   if(!Lire("export_t.bin",t)) return(-1);
   const int n=ArraySize(t);
   ArrayResize(r,n);
   for(int i=0;i<n;i++) r[i]=Commun(t[i]);
   if(!Ecrire("export_commun.bin",r)) return(-1);
   for(int k=0;k<NB_INDICES;k++)
     {
      for(int i=0;i<n;i++) r[i]=ParIndice(k,t[i]);
      if(!Ecrire("export_"+"indice"+IntegerToString(k)+".bin",r)) return(-1);
     }
   Print("EXPORT gmt=",(long)TimeGMT()," serveur=",(long)TimeTradeServer()," courante=",(long)TimeCurrent());
   return(n);
  }
"""


def minutes() -> np.ndarray:
    return np.arange(D, F, 60, dtype=np.int64)


def quelconques() -> np.ndarray:
    """Secondes tirees au sort et secondes autour des changements d'heure (Etats-Unis, Europe, Sydney)."""
    g = np.random.default_rng(GRAINE)
    a, b = temps.secondes_depuis_date("2017-01-01"), temps.secondes_depuis_date("2033-01-01")
    h = np.arange(a, b, 3600, dtype=np.int64)
    bords = [h[1:][np.diff(f(h).astype(int)) != 0] for f in (temps.heure_ete_us, temps.heure_ete_ue, temps.heure_ete_sydney)]
    bords = np.concatenate([x[:, None] + np.arange(-7300, 7301, 7)[None, :] for x in bords]).ravel()
    return np.unique(np.concatenate([g.integers(a, b, 500_000), bords, np.concatenate([[x - 1, x, x + 1] for x in bords[::50]])]))


def _emballer_commun(ete, jour, sec, jsem, jciv, regle, valide, ue, sydney):
    return (ete.astype(np.int64) | (jour << 1) | (sec << 20) | (jsem << 40) | (jciv << 44) | ((regle // 3600) << 48) | (valide.astype(np.int64) << 52)
            | (ue.astype(np.int64) << 53) | (sydney.astype(np.int64) << 54))


def _emballer(t, e, ph, m, d, f):
    return ((e + 1) | ((ph + 1) << 2) | ((m + 200000) << 4) | (np.where(d < 0, 0, t - d + 1) << 24) | (np.where(f < 0, 0, f - t) << 44))


def tableau(ind: int, t: np.ndarray, module=heures) -> np.ndarray:
    r = np.zeros((t.size, 13), np.int64)
    module.tableau(ind, t, r)
    return r


def emballer(t: np.ndarray, r: np.ndarray, module=heures):
    """(reponses communes a tous les indices, reponses de l'indice), comme le programme MQL5."""
    j = r[:, 1]
    valide = (j >= module.CALENDRIER[0]) & (j <= module.CALENDRIER[1])
    return (_emballer_commun(r[:, 0] == -14400, j, r[:, 2], r[:, 3], r[:, 10], r[:, 9], valide, r[:, 11], r[:, 12]),
            _emballer(t, r[:, 6], r[:, 4], r[:, 5], r[:, 7], r[:, 8]))


def laboratoire(ind: int, t: np.ndarray):
    """Les memes reponses, donnees par les fonctions du laboratoire. Hors seance principale, le laboratoire ne definit ni la phase ni la
    minute : la reference compare alors seulement « dans la seance ou non » (voir comparer_labo)."""
    nom = heures.INDICES[ind]
    dec = temps.decalage_ny(t)
    j = temps.jour_de_seance(t)
    commun = _emballer_commun(temps.heure_ete_us(t), j, (t + dec + 7 * 3600) % temps.JOUR, (j + 3) % 7, temps.jour_semaine_ny(t),
                              7 * 3600 + dec, np.ones(t.size, bool), temps.heure_ete_ue(t), temps.heure_ete_sydney(t))
    ouvert, d, f = horaires.bornes(nom, t)
    c = couts.config()
    s = next((c["seances_principales"][v["seance"]] for v in c["symboles"].values() if v["fusion"] == nom), None)
    if s is None:
        dans, minute = np.zeros(t.size, bool), np.zeros(t.size, np.int64)
    else:
        mn = couts._minutes_locales(t, s["fuseau"])
        dans, minute = (mn >= s["debut_min"]) & (mn < s["fin_min"]), mn - s["debut_min"]
    return commun, ouvert, d, f, dans, minute


def comparer_labo(ind: int, t: np.ndarray, r: np.ndarray, p: np.ndarray) -> int:
    """Nombre d'instants ou le portable n'est pas le laboratoire (fenetres, bornes, seance principale, minute de seance, heures)."""
    commun, ouvert, d, f, dans, minute = laboratoire(ind, t)
    # heure doublee de novembre : l'heure du serveur ne dit pas laquelle des deux ; ecartee ici, comptee a part
    masque = ~(np.int64(15) << np.int64(48))
    faux = (p & masque) != (commun & masque)
    faux |= (r[:, 6] == 1) != ouvert
    faux |= (r[:, 7] != d) | (r[:, 8] != f)
    faux |= (r[:, 4] == 1) != dans
    faux |= dans & (r[:, 5] != minute)
    return int(faux.sum())


def lancer(travail: Path) -> dict:
    m, q = minutes(), quelconques()
    t = np.concatenate([m, q])
    noms = [f"indice{k}" for k in range(len(heures.INDICES))]
    lus, comp, passe = mt5.faire("socle_heures", generer.bloc_heures() + PROGRAMME, {"t": t},
                                 {k: np.int64 for k in ["commun", *noms]}, travail)
    res = {"minutes": int(m.size), "secondes_quelconques": int(q.size), "premiere": temps.date_iso(D // temps.JOUR),
           "derniere": temps.date_iso(F // temps.JOUR - 1), "graine": GRAINE, "build_mt5": passe["build"], "duree_mt5_s": passe["duree_s"],
           "compilation": comp["resultat"], "indices": {},
           "heures_rendues_par_mt5_dans_le_testeur": {k: int(mt5.valeur(passe, k)) for k in ("gmt", "serveur", "courante")}}
    connu = (q >= temps.secondes_depuis_date("2019-01-01")) & (q < temps.secondes_depuis_date("2030-12-31"))
    juges, double, hors = {}, 0, 0
    for k, nom in enumerate(heures.INDICES):
        n = {"minutes": [0, 0], "quelconques": [0, 0], "mql5": [0, 0], "commun": [0, 0]}
        ouvertes = seance = 0
        for a in range(0, t.size, 1_000_000):              # par morceaux, pour la memoire
            x = t[a:a + 1_000_000]
            r = tableau(k, x)
            commun, code = emballer(x, r)
            est_minute = np.arange(a, a + x.size) < m.size
            n["mql5"][0] += x.size
            n["mql5"][1] += int((code != lus[noms[k]][a:a + x.size]).sum())
            for quoi, choix in (("minutes", est_minute), ("quelconques", ~est_minute & np.concatenate([np.zeros(m.size, bool), connu])[a:a + x.size])):
                if choix.any():
                    n[quoi][0] += int(choix.sum())
                    n[quoi][1] += comparer_labo(k, x[choix], r[choix], commun[choix])
            ouvertes += int((r[est_minute, 6] == 1).sum())
            seance += int((r[est_minute, 4] == 1).sum())
            if k == 0:
                n["commun"][0] += x.size
                n["commun"][1] += int((commun != lus["commun"][a:a + x.size]).sum())
                double += int((r[est_minute, 9] != 7 * 3600 + r[est_minute, 0]).sum())
                hors += int((r[:, 6] == -1).sum())
        juges[f"laboratoire contre Python, chaque minute, {nom}"] = _mesure(*n["minutes"])
        juges[f"laboratoire contre Python, secondes quelconques, {nom}"] = _mesure(*n["quelconques"])
        juges[f"Python contre MQL5, {nom}"] = _mesure(*n["mql5"])
        if k == 0:
            juges["Python contre MQL5, heure de New York, journee, serveur"] = _mesure(*n["commun"])
        res["indices"][nom] = {"minutes_ouvertes": ouvertes, "minutes_de_seance_principale": seance,
                               "sans_seance_principale_connue": bool(heures.SEANCE[k, 0] < 0)}
    res["egalites"] = juges
    res["minutes_ou_l_heure_du_serveur_est_double"] = double
    res["instants_hors_calendrier_vus_par_les_deux"] = hors
    res["contre_epreuves"] = contre_epreuves(t, m.size, lus, noms)
    return res


def _mesure(n: int, faux: int) -> dict:
    return {"valeurs": int(n), "differentes": int(faux), "identique": faux == 0}


# une operation changee expres dans l'ecriture Python : la comparaison avec MQL5 doit le voir
MUTATIONS = [("bascule d'ete a 8 h UTC", "* JOUR + 25200 and", "* JOUR + 28800 and"),
             ("journee qui commence une seconde plus tard", "return (t + decalage_ny(t) + 25200) // JOUR", "return (t + decalage_ny(t) + 25199) // JOUR"),
             ("fin de fenetre comprise", "if s >= a and s < b:", "if s >= a and s <= b:"),
             ("arret des demi-seances a 13:00", "else 47700", "else 46800"),
             ("arret compris", "if t >= fin:", "if t > fin:"),
             ("dernier dimanche faux", "return dernier - (dernier + 4) % 7", "return dernier - (dernier + 3) % 7"),
             ("Sydney : 1 h plus tard", "* JOUR - 28800 or", "* JOUR - 25200 or"),
             ("fin de seance comprise", "return 1 if m < SEANCE", "return 1 if m <= SEANCE"),
             ("calendrier plus long d'un jour", "j <= CALENDRIER[1]", "j <= CALENDRIER[1] + 1"),
             ("serveur : l'autre heure doublee", "ete_us(serveur - 10800)", "ete_us(serveur - 7200)")]


def contre_epreuves(t, n_minutes, lus, noms) -> dict:
    """Sur les minutes de 2024 et toutes les secondes quelconques ; un indice americain, un europeen, Sydney, Hong Kong."""
    from . import mutation
    an = temps.secondes_depuis_date("2024-01-01"), temps.secondes_depuis_date("2025-01-01")
    choix = np.flatnonzero(((t >= an[0]) & (t < an[1])) | (np.arange(t.size) >= n_minutes))
    x, r = t[choix], {}
    for nom, avant, apres in MUTATIONS:
        faux = mutation.module(heures, avant, apres)
        vus = 0
        for k in (0, 4, 8, 9):
            commun, code = emballer(x, tableau(k, x, faux), faux)
            vus += int((code != lus[noms[k]][choix]).sum()) + (int((commun != lus["commun"][choix]).sum()) if k == 0 else 0)
        r[nom] = vus
    return r
