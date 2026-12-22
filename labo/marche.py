"""JUGE — construit le « marché » complet donné au moteur : prix milieu par seconde + coûts du compte visé.

    marche = charger("USTEC", "2024-01-01", "2024-07-01")            # scénario de coûts « base »
    marche["sec"]                                    secondes cotées (UTC)
    marche["mo"], ["mh"], ["ml"], ["mc"]             prix milieu de la seconde : ouverture, haut, bas, clôture (points)
    marche["n"]                                      nombre de ticks de la seconde
    marche["agitation"]                              agitation du marché (1 = normale), connue AVANT la seconde
    marche["demi"]                                   demi-spread du compte visé (points) : heure, agitation, scénario
    marche["gliss"]                                  glissement de stop attendu (points), selon la volatilité du moment
    marche["spread_source"]                          spread de la source à la clôture de la seconde (information seule)
    marche["hab_jour"], ["hab_fin"]                  horaire habituel de la source : une ligne par journée de séance

CE QU'UN GÉNÉRATEUR D'ORDRES A LE DROIT DE LIRE pour décider à la seconde i (premier tick de la seconde) :
toutes les colonnes des secondes strictement antérieures, et pour la seconde i elle-même seulement `sec`, `mo`,
`agitation` et `demi`. Les colonnes `mh`, `ml`, `mc`, `n`, `gliss` et `spread_source` de la seconde i contiennent déjà
toute la seconde : les lire est une lecture du futur (détectée par outils/causalite.py).
De `hab_jour` et `hab_fin`, une stratégie ne lit que la ligne de la journée de séance EN COURS (et des précédentes) : la ligne
d'une journée suivante se calcule avec des journées qui n'ont pas encore eu lieu, la lire est donc aussi une lecture du futur
(détectée de même). `limites` et `fin_habituelle` ne lisent que la ligne de la journée de chaque instant demandé.

Fin utilisable d'une décision (`limites`) : la plus proche de la fin de la fenêtre officielle du courtier visé et de la
fin HABITUELLE de cotation de la source de ticks. L'horaire habituel d'une journée de séance est connu la veille : il
ne lit que les journées précédentes (`marche["hab_jour"]`, `marche["hab_fin"]`, voir `_habitudes`). Rien ne lit donc
les silences à venir. Un silence imprévu (panne, jour spécial inconnu du courtier visé) n'empêche pas d'entrer : la
position le traverse, et le moteur la solde aux prix de la reprise (stop exécuté au premier prix disponible).
`traverse_silence` compte ces trades.

Toute lecture passe par labo/donnees/acces.py, donc par le gardien des données scellées et de la zone de contrôle.
"""
from __future__ import annotations

import datetime as _dt
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from labo import couts, horaires, moteur
from labo.donnees import acces
from outils.temps import debut_journee, decalage_local, jour_de_seance

CONFIG = Path(__file__).resolve().parent / "config" / "moteur.json"
COLONNES = ("sec", "mo", "mh", "ml", "mc", "n", "spread_source", "agitation", "demi", "gliss")
COLONNES_LISIBLES_A_LA_DECISION = ("sec", "mo", "agitation", "demi")
CLES_HABITUDES = ("hab_jour", "hab_fin")      # horaire habituel : une ligne par journée de séance, connue la veille
MINUTES = 1440


@lru_cache(maxsize=1)
def config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def parametres_moteur() -> dict:
    """Paramètres d'exécution figés (les mêmes pour toutes les expériences), à passer à moteur.simuler.

    dist_min : distance minimale stop/objectif imposée par le courtier ; aucune valeur officielle publiée pour les
    indices de Fusion (labo/config/indices_fusion.json) : 0 en attendant la lecture sur le compte.
    gliss_marche : glissement supplémentaire des ordres au marché (0 : le délai d'exécution est déjà dans le moteur)."""
    c = config()
    return {"gliss_marche": float(c["gliss_marche"]), "dist_min": float(c["dist_min"])}


def habiller(m: dict, sym: str, scenario: str = "base", multiplicateur_gliss: float = 1.0) -> dict:
    """Ajoute les coûts (agitation, demi-spread, glissement de stop) à un marché brut, par une seule récurrence qui part
    du premier instant du tableau (marchés fabriqués, marchés modifiés par outils/causalite.py). Les marchés réels
    passent par `charger`, qui ancre la récurrence au début du mois précédent."""
    c = config()
    m["agitation"] = couts.agitation(m)
    m["demi"] = couts.demi_spread(sym, m["sec"], scenario, m["agitation"])
    m["gliss"] = moteur.glissement_stop(m, c["k_gliss"], c["demi_vie_gliss"]) * float(multiplicateur_gliss)
    if m.get("hab_jour") is None or m.get("hab_fin") is None:
        # marché fabriqué : horaire habituel tiré du tableau lui-même, par la même règle (il faut donc plusieurs
        # journées avant la première décision admise) ; un marché venu de `charger` garde le sien
        sec = np.asarray(m["sec"], dtype=np.int64)
        if sec.shape[0]:
            m["hab_jour"], m["hab_fin"] = _habitudes(sec, int(jour_de_seance(sec[0])), int(jour_de_seance(sec[-1])))
        else:
            m["hab_jour"], m["hab_fin"] = np.zeros(0, np.int64), np.zeros((0, MINUTES), np.int64)
    m["symbole"] = sym
    m["scenario"] = scenario
    m["multiplicateur_gliss"] = float(multiplicateur_gliss)
    return m


def _debut_mois(y: int, mo: int) -> int:
    """Minuit UTC du premier jour d'un mois civil, en secondes Unix."""
    return (_dt.date(y, mo, 1) - _dt.date(1970, 1, 1)).days * 86400


def _mois_de(t: int) -> tuple[int, int]:
    d = _dt.date(1970, 1, 1) + _dt.timedelta(days=int(t) // 86400)
    return d.year, d.month


def _decale(y: int, mo: int, k: int) -> tuple[int, int]:
    i = y * 12 + (mo - 1) + k
    return i // 12, i % 12 + 1


def _couverture(sec: np.ndarray, js: np.ndarray, m0: int, n_min: int, trou_s: int) -> np.ndarray:
    """Minutes « couvertes » à partir de la minute absolue m0 : celles qui contiennent une cotation, et celles qui
    séparent deux cotations d'une même journée de séance distantes d'au plus `trou_s` secondes."""
    couv = np.zeros(n_min, dtype=bool)
    if sec.shape[0] == 0 or n_min <= 0:
        return couv
    mn = (sec // 60 - m0).astype(np.int64)
    lie = (np.diff(sec) <= trou_s) & (js[1:] == js[:-1])
    a, b = mn[:-1][lie], mn[1:][lie]
    d = np.bincount(a, minlength=n_min + 2)[:n_min + 1] - np.bincount(b + 1, minlength=n_min + 2)[:n_min + 1]
    couv |= np.cumsum(d)[:n_min] > 0
    couv[mn] = True
    return couv


def _habitudes_bloc(sec: np.ndarray, ancre: int, jours: np.ndarray, r: dict, trou_s: int) -> np.ndarray:
    """Horaire habituel des journées de séance `jours` (toutes du même mois civil), à partir des seules cotations
    situées entre l'ancre (début du mois civil précédent) et le début de chaque journée.

    Rend un tableau [journée, minute de séance] : fin habituelle (seconde UTC) du créneau de cotation qui contient la
    minute, ou -1 si la source ne cote pas d'habitude à cette minute (ou si le passé est trop court pour le dire)."""
    res = np.full((jours.shape[0], MINUTES), -1, np.int64)
    if jours.shape[0] == 0:
        return res
    fin_bloc = int(debut_journee(int(jours.max())))
    sec = sec[(sec >= ancre) & (sec < fin_bloc)]
    if sec.shape[0] == 0:
        return res
    # journée de séance de chaque cotation : par les débuts de journée (quelques dizaines), bien plus vite que seconde par seconde
    j_bloc = np.arange(int(jour_de_seance(sec[:1])[0]), int(jour_de_seance(sec[-1:])[0]) + 2, dtype=np.int64)
    js = j_bloc[np.searchsorted(debut_journee(j_bloc), sec, side="right") - 1]
    m0 = ancre // 60
    n_min = (fin_bloc - ancre) // 60 + 1
    couv = _couverture(sec, js, m0, n_min, trou_s)
    presents, nb = np.unique(js, return_counts=True)
    bons = presents[(nb >= int(r["secondes_min"])) & (debut_journee(presents) >= ancre)]
    if bons.shape[0] == 0:
        return res
    fuseaux = tuple(r["fuseaux"])
    midi = debut_journee(bons) + 12 * 3600
    dec_bons = {z: decalage_local(z, midi) // 60 for z in fuseaux}
    minutes = np.arange(MINUTES, dtype=np.int64)
    trou_min = max(1, trou_s // 60)
    for i, j in enumerate(jours.tolist()):
        avant = np.flatnonzero(bons < j)
        ref_g = avant[-int(r["jours"]):]
        ref_s = avant[(j - bons[avant]) % 7 == 0][-int(r["meme_jour"]):]
        if ref_g.shape[0] < int(r["jours_min"]) or ref_s.shape[0] < int(r["meme_jour_min"]):
            continue
        d0 = int(debut_journee(j))
        base = (d0 - ancre) // 60 + minutes
        seuil_g = int(np.ceil(float(r["part"]) * ref_g.shape[0] - 1e-9))
        seuil_s = int(r["meme_jour_min"])
        ouv = np.ones(MINUTES, dtype=bool)
        for z in fuseaux:
            dec_j = int(decalage_local(z, np.array([d0 + 12 * 3600]))[0]) // 60
            for refs, seuil in ((ref_g, seuil_g), (ref_s, seuil_s)):
                if seuil <= 0:
                    continue
                vus = np.zeros(MINUTES, np.int64)
                for k in refs.tolist():
                    idx = base + (int(bons[k]) - j) * MINUTES + (dec_j - int(dec_bons[z][k]))
                    ok = (idx >= 0) & (idx < n_min)
                    vus += couv[np.where(ok, idx, 0)] & ok
                ouv &= vus >= seuil
        # un creux plus court que `trou_s` entre deux minutes habituelles ne coupe pas le créneau
        f = np.flatnonzero(ouv)
        if f.shape[0] == 0:
            continue
        saut = np.diff(f)
        for a, n in zip(f[:-1][(saut > 1) & (saut <= trou_min)].tolist(), saut[(saut > 1) & (saut <= trou_min)].tolist()):
            ouv[a:a + n] = True
        fermes = np.flatnonzero(~ouv)
        k = np.searchsorted(fermes, minutes, side="left")
        prochain = np.where(k < fermes.shape[0], fermes[np.minimum(k, max(fermes.shape[0] - 1, 0))] if fermes.shape[0] else MINUTES, MINUTES)
        # fin du créneau = début de sa dernière minute habituelle (la minute de fermeture elle-même n'est pas utilisable)
        res[i] = np.where(ouv, d0 + 60 * (prochain - 1), -1)
    return res


def _habitudes(sec: np.ndarray, j_a: int, j_b: int, reglages: dict | None = None, trou_s: int | None = None):
    """Horaire habituel de cotation de la source pour les journées de séance j_a..j_b (incluses).

    RÈGLE (figée, labo/config/moteur.json, « habitudes ») — pour une journée J, on regarde les journées précédentes
    qui ont assez coté (au moins `secondes_min` secondes) depuis le début du mois civil qui précède celui de J :
    une minute est « habituelle » si la source la couvrait pendant au moins `part` des `jours` dernières journées.
    Réglage retenu par la mesure labo/mesures/horaire_habituel.py : 9 journées sur les 10 dernières, minute repérée
    en heure de New York. Une minute que la source ne cote pas le vendredi (fermeture avancée) est ainsi écartée tous
    les jours : c'est le prix de la simplicité. Deux raffinements existent et restent éteints, parce que la mesure
    ne les a pas départagés de la règle simple (moins d'un dixième d'écart sur la part de trades piégés) : exiger
    aussi `meme_jour_min` des `meme_jour` dernières journées du même jour de la semaine, et repérer la minute dans
    plusieurs fuseaux (`fuseaux`) pour suivre les pauses qui se décalent aux changements d'heure d'une autre place.
    Rien de la journée J ni de ses suivantes n'est lu : l'horaire d'une journée est connu la veille. Il ne dépend pas
    non plus de la période demandée (ancrage au mois civil, comme les coûts)."""
    c = config()
    r = reglages or c["habitudes"]
    trou_s = int(c["trou_s"]) if trou_s is None else int(trou_s)
    sec = np.asarray(sec, dtype=np.int64)
    jours = np.arange(int(j_a), int(j_b) + 1, dtype=np.int64)
    fins = np.full((jours.shape[0], MINUTES), -1, np.int64)
    mois = (jours * 86400).astype("datetime64[s]").astype("datetime64[M]").astype(np.int64)      # mois depuis 1970-01
    for mm in np.unique(mois).tolist():
        sel = mois == mm
        ancre = _debut_mois(*_decale(1970 + mm // 12, mm % 12 + 1, -1))
        fin_bloc = int(debut_journee(int(jours[sel].max())))
        i0, i1 = np.searchsorted(sec, [ancre, fin_bloc], side="left")
        fins[sel] = _habitudes_bloc(sec[i0:i1], ancre, jours[sel], r, trou_s)
    return jours, fins


def fin_habituelle(m: dict, t: np.ndarray) -> np.ndarray:
    """Fin habituelle (seconde UTC) du créneau de cotation de la source qui contient chaque instant ; -1 si la source
    ne cote pas d'habitude à cet instant, ou si l'horaire de cette journée n'est pas connu."""
    hj, hf = m.get("hab_jour"), m.get("hab_fin")
    if hj is None or hf is None:
        raise KeyError("marché sans horaire habituel : le charger par marche.charger ou le compléter par marche.habiller")
    t = np.asarray(t, dtype=np.int64)
    res = np.full(t.shape[0], -1, np.int64)
    if t.shape[0] == 0 or hj.shape[0] == 0:
        return res
    j = jour_de_seance(t)
    k = np.minimum(np.searchsorted(hj, j, side="left"), hj.shape[0] - 1)
    minute = (t - debut_journee(j)) // 60
    ok = (hj[k] == j) & (minute >= 0) & (minute < MINUTES)
    res[ok] = hf[k[ok], minute[ok]]
    return res


def traverse_silence(sec: np.ndarray, t_entree: np.ndarray, t_sortie: np.ndarray, trou_s: int | None = None) -> np.ndarray:
    """Vrai pour chaque trade qui a traversé un silence de la source de plus de `trou_s` secondes (silence commencé à
    l'entrée ou après, fini à la sortie au plus tard)."""
    sec = np.asarray(sec, dtype=np.int64)
    trou_s = int(config()["trou_s"]) if trou_s is None else int(trou_s)
    te, ts = np.asarray(t_entree, dtype=np.int64), np.asarray(t_sortie, dtype=np.int64)
    long_ = np.diff(sec) > trou_s
    avant, apres = sec[:-1][long_], sec[1:][long_]
    if avant.shape[0] == 0:
        return np.zeros(te.shape[0], dtype=bool)
    k = np.searchsorted(avant, te, side="left")
    return (k < avant.shape[0]) & (apres[np.minimum(k, avant.shape[0] - 1)] <= ts)


def charger(sym: str, debut: str, fin: str, scenario: str = "base", motif: str = "", multiplicateur_gliss: float = 1.0,
            regard_controle: tuple | None = None, mois_absents: str = "erreur") -> dict:
    """Marché de [debut, fin) (dates ISO, UTC, fin exclue), coûts compris.

    ANCRAGE MENSUEL. Les moyennes des coûts ont de la mémoire (agitation : six heures cotées). Pour que le marché
    d'un instant ne dépende ni du début ni de la fin de la période demandée — au bit près —, l'agitation et le
    glissement d'un instant du mois civil M (UTC) sont toujours calculés par la même récurrence : elle part, à l'état
    neutre, du premier instant coté du mois M − 1 et ne lit rien d'autre que les mois M − 1 et M. Lire une période
    en une fois ou mois par mois donne donc exactement les mêmes prix, les mêmes spreads et les mêmes trades.
    Le mois qui précède la période est lu pour cela (toléré s'il est absent : début de l'historique).

    regard_controle=(étape, motif) est exigé si la période touche la zone de contrôle (le regard est compté).
    mois_absents : "erreur" (défaut) refuse une période dont un mois manque ; "tolerer" l'accepte et la liste
    des mois manquants est rendue dans marche["mois_absents"]."""
    c = config()
    d, f = acces._s(debut), acces._s(fin)
    if f <= d:
        raise ValueError(f"période vide ou à l'envers : {debut} → {fin}")
    y0, m0 = _mois_de(d)
    ancre = _debut_mois(*_decale(y0, m0, -1))
    elan = -((ancre - d) // 86400)                              # jours entiers, arrondis vers le haut, jusqu'à l'ancre
    m = acces.charger_milieu(sym, debut, fin, motif or f"marche {sym} {debut} {fin}", regard_controle=regard_controle,
                             mois_absents=mois_absents, elan_jours=elan)
    sec = m["sec"]
    agit = np.ones(sec.shape[0], np.float64)
    gliss = np.zeros(sec.shape[0], np.float64)
    y, mo = y0, m0
    while _debut_mois(y, mo) < f:
        i0 = int(np.searchsorted(sec, _debut_mois(*_decale(y, mo, -1)), side="left"))
        i1 = int(np.searchsorted(sec, _debut_mois(y, mo), side="left"))
        i2 = int(np.searchsorted(sec, _debut_mois(*_decale(y, mo, 1)), side="left"))
        if i2 > i1:
            morceau = {"sec": sec[i0:i2], "mc": m["mc"][i0:i2], "n": m["n"][i0:i2]}
            agit[i1:i2] = couts.agitation(morceau)[i1 - i0:]
            gliss[i1:i2] = moteur.glissement_stop(morceau, c["k_gliss"], c["demi_vie_gliss"])[i1 - i0:]
        y, mo = _decale(y, mo, 1)
    m["agitation"] = agit
    m["demi"] = couts.demi_spread(sym, sec, scenario, agit)
    m["gliss"] = gliss * float(multiplicateur_gliss)
    m["symbole"], m["scenario"], m["multiplicateur_gliss"] = sym, scenario, float(multiplicateur_gliss)
    m["hab_jour"], m["hab_fin"] = _habitudes(sec, int(jour_de_seance(d)), int(jour_de_seance(f - 1)))
    a = int(np.searchsorted(sec, d, side="left"))
    for k in COLONNES:
        m[k] = m[k][a:]
    m["debut"], m["fin"] = debut, fin
    return m


def fin_cotation(sec: np.ndarray, t: np.ndarray, trou_s: int | None = None) -> np.ndarray:
    """Pour chaque instant de `t` : instant de la dernière cotation avant le prochain silence de plus de `trou_s`
    secondes (la dernière cotation des données s'il n'y en a pas ; -1 si `t` est après la dernière cotation).

    INFORMATION SEULEMENT (mesures, contrôles après coup) : cette fonction lit le futur. Aucune règle d'admission ni
    heure limite ne doit s'en servir — `limites` ne s'en sert pas."""
    sec = np.asarray(sec, dtype=np.int64)
    t = np.asarray(t, dtype=np.int64)
    if trou_s is None:
        trou_s = int(config()["trou_s"])
    if sec.shape[0] == 0:
        return np.full(t.shape[0], -1, np.int64)
    fins = np.concatenate([sec[:-1][np.diff(sec) > trou_s], sec[-1:]])
    k = np.searchsorted(fins, t, side="left")
    res = np.full(t.shape[0], -1, np.int64)
    ok = k < fins.shape[0]
    res[ok] = fins[k[ok]]
    return res


def limites(m: dict, t_dec: np.ndarray, sym: str | None = None) -> dict:
    """Fin utilisable de chaque décision et heure limite à donner au moteur.

    fin        : min(fin de la fenêtre du courtier visé, fin habituelle de cotation de la source) ; -1 si le courtier
                 est fermé ou si la source ne cote pas d'habitude à cette heure. Connue à la décision : rien du futur.
    t_limite   : fin − marge_limite_s (colonne « t_limite » des ordres : sortie forcée avant la fin)
    admis(d)   : décisions admises pour une durée maximale d : t_dec + d + marge_admission_s <= fin"""
    c = config()
    sym = sym or m["symbole"]
    t_dec = np.asarray(t_dec, dtype=np.int64)
    ouvert, _debut, fin_f = horaires.bornes(sym, t_dec)
    fin_h = fin_habituelle(m, t_dec)
    fin = np.where(ouvert & (fin_h >= 0), np.minimum(fin_f, fin_h), -1).astype(np.int64)
    marge_adm = int(c["marge_admission_s"])

    def admis(duree) -> np.ndarray:
        return (fin >= 0) & (t_dec + np.asarray(duree, dtype=np.int64) + marge_adm <= fin)

    return {"fin": fin, "t_limite": np.where(fin >= 0, fin - int(c["marge_limite_s"]), -1).astype(np.int64), "admis": admis}


def journees(m: dict, min_secondes: int = 3600) -> np.ndarray:
    """Journées de séance présentes (au moins `min_secondes` secondes cotées)."""
    from labo.calendrier import journees as _j
    return _j(m["sec"], min_secondes)
