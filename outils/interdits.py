"""JUGE — détection des « faux trades gagnants » interdits par le §6.

Contrôles faits sur la liste des ordres exécutés (voir le format dans outils/score.py) :

  martingale / lot augmenté après une perte ......... la taille (fraction du capital) augmente juste après une perte
  grille / moyenne à la baisse ...................... un ordre ajouté dans le sens d'une position ouverte en perte
  stop absent ...................................... pas de stop initial
  stop repoussé .................................... stop final plus loin du prix d'entrée que le stop initial
  stop caché / perte au-delà du stop ................ perte réalisée très au-delà du stop sans motif « gap »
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


def controler(tr) -> list[str]:
    """tr : DataFrame des ordres. Renvoie la liste des infractions (vide si tout est propre)."""
    inf: list[str] = []
    n = len(tr)
    if n == 0:
        return inf
    te = tr["t_entree"].to_numpy(np.int64)
    ts = tr["t_sortie"].to_numpy(np.int64)
    sens = tr["sens"].to_numpy(np.int64)
    pe = tr["prix_entree"].to_numpy(np.float64)
    ps = tr["prix_sortie"].to_numpy(np.float64)
    frac = tr["fraction"].to_numpy(np.float64)
    sl0 = tr["sl_initial"].to_numpy(np.float64) if "sl_initial" in tr else np.full(n, np.nan)
    sl1 = tr["sl_final"].to_numpy(np.float64) if "sl_final" in tr else sl0
    ouvert = tr["ouvert_fin"].to_numpy(bool) if "ouvert_fin" in tr else np.zeros(n, bool)
    motif = tr["motif"].astype(str).to_numpy() if "motif" in tr else np.array([""] * n)

    # --- exécution impossible
    if (ts < te).any():
        inf.append(f"exécution impossible : {int((ts < te).sum())} sorties avant l'entrée")
    if ((pe <= 0) | (ps <= 0) | ~np.isfinite(pe) | ~np.isfinite(ps)).any():
        inf.append("exécution impossible : prix nuls, négatifs ou non finis")
    if (np.abs(sens) != 1).any():
        inf.append("sens invalide (ni +1 ni -1)")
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
        repousse = dist1 > dist0 * (1 + 1e-9) + 1e-9
        if repousse.any():
            inf.append(f"stop repoussé (éloigné après l'entrée) sur {int(repousse.sum())} ordres")
        perte = -sens * (ps - pe)                      # > 0 si le trade perd
        bon = dist0 > 0
        gap = np.char.find(np.char.lower(motif), "gap") >= 0
        au_dela = bon & (perte > 1.5 * dist0 + 1e-9) & ~gap
        if au_dela.sum() > max(3, 0.01 * n):
            inf.append(f"stop caché : {int(au_dela.sum())} pertes dépassent 1,5 fois la distance du stop sans gap")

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
    res_o = sens_o * (ps_o - pe_o)

    # --- martingale : taille en hausse après une perte (comparée à ce qui se passe après un gain)
    ordre_s = np.argsort(ts, kind="stable")
    ts_s = ts[ordre_s]
    res_s = (sens * (ps - pe))[ordre_s]
    frac_s = frac[ordre_s]
    hausse_apres_perte = 0
    nb_pertes = 0
    hausse_apres_gain = 0
    nb_gains = 0
    for i in range(n):
        # dernier trade clôturé avant l'entrée de l'ordre i
        k = np.searchsorted(ts_s, te_o[i], side="right") - 1
        if k < 0:
            continue
        grandit = frac_o[i] > TOLERANCE_TAILLE * frac_s[k]
        if res_s[k] < 0:
            nb_pertes += 1
            hausse_apres_perte += grandit
        else:
            nb_gains += 1
            hausse_apres_gain += grandit
    if nb_pertes >= MIN_PERTES:
        part_p = hausse_apres_perte / nb_pertes
        part_g = hausse_apres_gain / max(1, nb_gains)
        if part_p > PART_MARTINGALE and part_p > 2.0 * part_g + 0.05:
            inf.append(f"martingale : la taille augmente après {100 * part_p:.0f} % des pertes "
                       f"(contre {100 * part_g:.0f} % des gains)")

    # --- grille / moyenne à la baisse et couverture d'une perte : besoin des positions ouvertes à chaque entrée
    nb_moyenne = 0
    nb_couverture = 0
    actifs: list[int] = []
    for i in range(n):
        t = te_o[i]
        actifs = [k for k in actifs if ts_o[k] > t]
        for k in actifs:
            # la position k est-elle en perte au moment de l'entrée i ? (prix d'entrée de i comme repère)
            flottant = sens_o[k] * (pe_o[i] - pe_o[k])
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
