"""JUGE — détection des « faux trades gagnants » interdits par le §6.

Contrôles faits sur la liste des ordres exécutés (voir le format dans outils/score.py) :

  martingale / lot augmenté après une perte ......... la taille (fraction du capital) augmente juste après une perte
  grille / moyenne à la baisse ...................... un ordre ajouté dans le sens d'une position ouverte en perte
  stop absent ...................................... pas de stop initial
  stop repoussé .................................... stop final plus loin du prix d'entrée que le stop initial
  stop caché / perte au-delà du stop ................ sortie très au-delà du stop sans motif « gap » : plus loin que
                                                     le plus grand de (la moitié de la distance du stop, 6 spreads)
                                                     sur plus de 1 % des ordres (mesure : rapports/etape1/stop_cache.json)
  perte laissée ouverte ............................. position gardée d'une séance à l'autre ou encore ouverte en perte à la fin
  couverture pour masquer une perte ................. position de sens opposé ouverte pendant qu'une position est en perte
  exécution impossible ............................. sortie avant l'entrée, durée nulle, prix non positifs

L'arbitrage de latence et l'exploitation d'erreurs de cotation ne se voient pas dans une liste de trades :
ils sont empêchés en amont (moteur : exécution après le délai, au prix suivant disponible ; données : pics retirés)
et contrôlés par outils/tests_pieges.py.
"""
from __future__ import annotations

import numpy as np

from outils.temps import jour_de_seance

TOLERANCE_TAILLE = 1.25      # une taille > 1,25 × la précédente juste après une perte est suspecte
PART_MARTINGALE = 0.60       # ... si cela arrive après plus de 60 % des pertes (et rarement après les gains)
MIN_PERTES = 20
PART_DISTANCE_STOP = 0.5     # un stop honnête n'est pas dépassé de plus de la moitié de sa distance...
SPREADS_AU_DELA = 6.0        # ... ou de 6 spreads (saut entre deux ticks en marché agité), sauf motif « gap »
PART_ORDRES_AU_DELA = 0.01   # tolérance : 1 % des ordres (et au moins 3)
RAPPORT_TAILLE_APRES_PERTE = 1.10   # hausse de taille (par rapport au trade précédent) après une perte / après un gain


def controler(tr) -> list[str]:
    """tr : DataFrame des ordres. Renvoie la liste des infractions (vide si tout est propre)."""
    inf: list[str] = []
    n = len(tr)
    if n == 0:
        return inf
    for nom in ("t_entree", "t_sortie"):
        if not np.isfinite(tr[nom].to_numpy(np.float64)).all():
            return [f"exécution impossible : {nom} absent ou non fini"]
    te = tr["t_entree"].to_numpy(np.int64)
    ts = tr["t_sortie"].to_numpy(np.int64)
    sens_brut = tr["sens"].to_numpy(np.float64)
    if not np.isin(sens_brut, (-1.0, 1.0)).all():
        # ni +1 ni −1 (1,9 ou une valeur absente par exemple) : rien de ce qui suit n'aurait de sens
        return [f"sens invalide (ni +1 ni -1) sur {int((~np.isin(sens_brut, (-1.0, 1.0))).sum())} ordres"]
    sens = sens_brut.astype(np.int64)
    pe = tr["prix_entree"].to_numpy(np.float64)
    ps = tr["prix_sortie"].to_numpy(np.float64)
    frac = tr["fraction"].to_numpy(np.float64)
    sl0 = tr["sl_initial"].to_numpy(np.float64) if "sl_initial" in tr else np.full(n, np.nan)
    sl1 = tr["sl_final"].to_numpy(np.float64) if "sl_final" in tr else sl0
    ouvert = tr["ouvert_fin"].to_numpy(bool) if "ouvert_fin" in tr else np.zeros(n, bool)
    gap = tr["motif"].astype(str).str.lower().str.contains("gap", regex=False).to_numpy(bool) if "motif" in tr else np.zeros(n, bool)
    # spread payé à l'entrée, en points (0 si la table ne le donne pas : la règle revient alors à la seule distance)
    spread = (tr["cout_spread_frac"].to_numpy(np.float64) * pe) if "cout_spread_frac" in tr else np.zeros(n)
    spread = np.where(np.isfinite(spread) & (spread > 0), spread, 0.0)

    # --- exécution impossible
    if (ts < te).any():
        inf.append(f"exécution impossible : {int((ts < te).sum())} sorties avant l'entrée")
    if ((pe <= 0) | (ps <= 0) | ~np.isfinite(pe) | ~np.isfinite(ps)).any():
        inf.append("exécution impossible : prix nuls, négatifs ou non finis")
    if ((frac <= 0) | ~np.isfinite(frac)).any():
        inf.append("taille invalide (fraction du capital nulle, négative ou non finie)")

    # --- stop absent / repoussé / perte au-delà du stop
    sans_stop = ~np.isfinite(sl0) | (sl0 <= 0)
    if sans_stop.any():
        inf.append(f"stop absent sur {int(sans_stop.sum())} ordres")
    else:
        dist0 = sens * (pe - sl0)
        if (dist0 <= 0).any():
            inf.append(f"stop du mauvais côté du prix d'entrée sur {int((dist0 <= 0).sum())} ordres")
        dist1 = sens * (pe - sl1)
        repousse = dist1 > dist0 + 1e-9 * (np.abs(dist0) + np.abs(pe)) + 1e-12
        if repousse.any():
            inf.append(f"stop repoussé (éloigné après l'entrée) sur {int(repousse.sum())} ordres")
        depassement = sens * (sl0 - ps)                # > 0 si la sortie s'est faite au-delà du stop
        bon = dist0 > 0
        tolerance = np.maximum(PART_DISTANCE_STOP * dist0, SPREADS_AU_DELA * spread)
        au_dela = bon & (depassement > tolerance + 1e-9) & ~gap
        if au_dela.sum() > max(3, PART_ORDRES_AU_DELA * n):
            inf.append(f"stop caché : {int(au_dela.sum())} sorties au-delà du stop de plus de la moitié de sa distance "
                       f"et de plus de {SPREADS_AU_DELA:g} spreads, sans gap")

    # --- positions gardées d'une séance à l'autre / pertes laissées ouvertes
    js_e = jour_de_seance(te)
    js_s = jour_de_seance(ts)
    if (js_e != js_s).any():
        inf.append(f"perte laissée ouverte : {int((js_e != js_s).sum())} positions gardées d'une séance à l'autre")
    perd = sens * (ps - pe) < 0
    if (ouvert & perd).sum() > 0 and (ouvert & perd).sum() > max(2, 0.002 * n):
        inf.append(f"perte laissée ouverte : {int((ouvert & perd).sum())} positions encore ouvertes en perte à la fin du test")

    # --- ordre chronologique pour les contrôles de séquence
    ordre = np.argsort(te, kind="stable")
    te_o, ts_o, sens_o, pe_o, ps_o, frac_o = te[ordre], ts[ordre], sens[ordre], pe[ordre], ps[ordre], frac[ordre]
    spread_o = spread[ordre]
    res_o = sens_o * (ps_o - pe_o)

    # --- martingale : taille en hausse après une perte (comparée à ce qui se passe après un gain)
    ordre_s = np.argsort(ts, kind="stable")
    ts_s = ts[ordre_s]
    res_s = (sens * (ps - pe))[ordre_s]
    frac_s = frac[ordre_s]
    # dernier trade clôturé avant l'entrée de chaque ordre
    kk = np.searchsorted(ts_s, te_o, side="right") - 1
    connu = kk >= 0
    grandit = np.zeros(n, bool)
    grandit[connu] = frac_o[connu] > TOLERANCE_TAILLE * frac_s[kk[connu]]
    apres_perte = np.zeros(n, bool)
    apres_perte[connu] = res_s[kk[connu]] < 0
    nb_pertes = int((connu & apres_perte).sum())
    nb_gains = int((connu & ~apres_perte).sum())
    hausse_apres_perte = int((connu & apres_perte & grandit).sum())
    hausse_apres_gain = int((connu & ~apres_perte & grandit).sum())
    if nb_pertes >= MIN_PERTES:
        part_p = hausse_apres_perte / nb_pertes
        part_g = hausse_apres_gain / max(1, nb_gains)
        if part_p > PART_MARTINGALE and part_p > 2.0 * part_g + 0.05:
            inf.append(f"martingale : la taille augmente après {100 * part_p:.0f} % des pertes "
                       f"(contre {100 * part_g:.0f} % des gains)")
        elif nb_gains >= MIN_PERTES:
            # lot augmenté après une perte : la taille, rapportée à celle du trade qui vient de se clôturer, monte plus
            # après une perte qu'après un gain. (Comparer les tailles elles-mêmes accuserait à tort une stratégie qui a
            # deux sortes de trades, des gros et des petits, dont les uns gagnent plus souvent que les autres.)
            variation = np.zeros(n)
            variation[connu] = np.log(frac_o[connu] / frac_s[kk[connu]])
            la = variation[connu & apres_perte]
            lg = variation[connu & ~apres_perte]
            rapport = float(np.exp(la.mean() - lg.mean()))
            et = float(np.sqrt(la.var(ddof=1) / la.shape[0] + lg.var(ddof=1) / lg.shape[0]))
            z = (la.mean() - lg.mean()) / et if et > 0 else (np.inf if rapport > 1 else 0.0)
            if rapport > RAPPORT_TAILLE_APRES_PERTE and z > 3.0:
                inf.append(f"martingale / lot augmenté après une perte : la taille monte de × {rapport:.2f} après une perte "
                           f"par rapport à après un gain")

    # --- grille / moyenne à la baisse et couverture d'une perte : besoin des positions ouvertes à chaque entrée
    nb_moyenne = 0
    nb_couverture = 0
    actifs: list[int] = []
    for i in range(n):
        t = te_o[i]
        actifs = [k for k in actifs if ts_o[k] > t]
        for k in actifs:
            # la position k est-elle en perte au moment de l'entrée i ? Repère : la cotation à laquelle k serait
            # clôturée à cet instant (prix d'entrée de i, moins le spread si i est de même sens que k)
            cote = pe_o[i] - sens_o[k] * spread_o[i] if sens_o[i] == sens_o[k] else pe_o[i]
            flottant = sens_o[k] * (cote - pe_o[k])
            en_perte = flottant < -1e-9 * pe_o[k] - 1e-12
            if en_perte and sens_o[i] == sens_o[k]:
                nb_moyenne += 1
                break
            if en_perte and sens_o[i] == -sens_o[k]:
                nb_couverture += 1
                break
        actifs.append(i)
    if nb_moyenne > max(5, 0.02 * n):
        inf.append(f"grille / moyenne à la baisse : {nb_moyenne} ordres ajoutés dans le sens d'une position en perte")
    if nb_couverture > max(5, 0.02 * n):
        inf.append(f"couverture d'une perte : {nb_couverture} ordres de sens opposé ouverts pendant qu'une position perd")
    return inf
