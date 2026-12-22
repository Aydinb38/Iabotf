"""JUGE — stabilité d'un résultat (§5, porte, ligne 4) : il tient sur plusieurs périodes ET avec des réglages voisins.

Le juge reçoit des LISTES D'ORDRES (celle du champion sur la zone de recherche, celle du champion sur la zone de
contrôle, une par réglage voisin) et calcule lui-même les gains de chaque journée avec outils/score.py : une journée a
donc toujours sa date, l'ordre du temps ne dépend pas du fichier, et une liste refusée par le juge du score est refusée
ici. La mesure est la croissance du capital réinvesti (moyenne de log(1 + gain du jour)), comme pour le score.
Trois contrôles, tous exigés :

  PÉRIODES   les journées testées (dans la zone de recherche) sont coupées en N_BLOCS blocs consécutifs de même taille ;
             la croissance doit être > 0 dans au moins PART_BLOCS des blocs, le pire bloc ne doit pas perdre plus que ce
             que gagne le bloc moyen, et le dernier tiers de la période doit garder au moins PART_FIN de la croissance
             moyenne (un avantage éteint est refusé).
  CONTRÔLE   toute la zone de contrôle, dont les dates sont prises dans labo/config/decoupage.json (jamais choisies) : au
             moins 60 journées, une borne basse positive, ET une croissance au moins égale à la moitié de celle de la zone
             de recherche. Un ordre daté hors de la zone, ou une liste recopiée de la recherche, est un refus.
             La liste doit être celle de ses décisions : le juge les rejoue sur les vrais cours de la zone, mois par mois
             (outils/temoin.py, `lier`), et exige les mêmes ordres. Des journées de la recherche redatées et retouchées
             n'ont pas les prix de la zone : refus. Que ces décisions sont bien celles du bot se prouve avec
             outils/causalite.py, lancé sur la période de contrôle (la porte doit l'exiger).
             Le niveau de la borne basse est 20 % pour le premier regard, et il est durci (Šidák) selon le RANG du regard :
             au k-ième, 1 − 0,8^(1/k). Le rang est lu dans le registre du gardien (outils/scelle.py, `rang_du_regard`) :
             chaque lecture de la zone compte ; les lectures d'une même journée faites pour un même champion (leur motif
             porte « champion <12 premiers caractères de l'empreinte de sa liste> ») comptent ensemble pour une, mais
             présenter plusieurs listes de contrôle pour un même champion compte à chaque fois. Le même champion rejugé
             avec la même liste de contrôle retrouve son rang : relancer ne change pas le verdict. Sans regard inscrit au
             registre, la liste de contrôle n'est pas jugée du tout (refus sans aucun chiffre).
  VOISINS    pour CHAQUE réglage chiffré du champion, on teste une valeur un peu plus basse ET une un peu plus haute
             (écart de 5 % à 25 % ; pour un réglage entier, la valeur d'à côté si elle représente au moins 5 % ; pour un
             réglage nul, au moins ECART_NUL d'écart : l'exprimer dans une unité où cela a un sens), sur les mêmes
             journées que le champion. Un réglage « tient » si ses deux voisins gardent au moins la moitié de la croissance
             du champion. Il faut : les deux côtés testés pour chaque réglage, au moins PART_REGLAGES des réglages qui
             tiennent, et aucun voisin perdant : on est sur un plateau, pas sur un pic. Un voisin qui a exactement les
             gains du champion, ou d'un autre voisin, est refusé (liste recopiée, ou réglage sans effet : le retirer).
             La liste des réglages est extraite par ce script du fichier de configuration du champion : toutes les valeurs
             chiffrées, y compris un nombre écrit en texte (« 1 000 », « −20 ») et une clé qui commence par « _ ». Un chiffre
             mêlé à autre chose dans un texte (« 10 pts », « 10:30 ») ou dans un nom (« ema_50 ») est un refus : écrire le
             nombre seul, avec son nom. Exceptions : le chemin d'un fichier du projet (son empreinte va dans le rapport) et
             le nom d'un indice. Seuls les noms de CONSTANTES_ADMISES peuvent être déclarés dans `_constantes`, une liste. Un réglage collé à une limite n'a besoin que
             d'un côté si `bornes` dit lequel et pourquoi (raison écrite). « sans_voisin » n'est accepté que si
             l'extraction ne trouve aucun réglage.

Le rapport affiche aussi le résultat corrigé du nombre total d'essais (Deflated Sharpe Ratio, compteur automatique).

Entrée : un fichier JSON (chemins relatifs à la racine du projet)
    {"periode": ["2021-01-01", "2025-12-01"]            la période du champion (ou une liste de périodes),
     "champion": "rapports/.../champion.parquet",       sa liste d'ordres sur la zone de recherche,
     "symbole": "USTEC",                                son indice,
     "controle": "rapports/.../controle.parquet",       sa liste d'ordres sur la zone de contrôle,
     "decisions_controle": "rapports/.../controle.npz", ses décisions sur cette zone (outils/rejouer_ticks.lire_decisions),
     "config_champion": "rapports/.../config.json",     son fichier de configuration,
     "voisins": [{"parametre": "tp", "valeur": 10, "table": "rapports/.../tp_10.parquet"}, ...],
     "bornes": {"pause_s": {"cote": "basse", "raison": "phrase d'au moins 20 caractères"}},   côté impossible,
     "sans_voisin": "raison écrite si le champion n'a aucun réglage chiffré"}

    python outils/stabilite.py --entree rapports/etape5/stabilite_entree.json --sortie rapports/etape5/stabilite.json --etape 5
    --champion t.parquet          remplace « champion » de l'entrée
    --config-champion c.json      remplace « config_champion » de l'entrée
Code retour : 0 si le résultat est stable, 1 sinon (entrée illisible comprise : raison écrite dans le rapport).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import scelle, score, stats  # noqa: E402

N_BLOCS = 6
PART_BLOCS = 2.0 / 3.0
PART_REGLAGES = 0.75
PART_FIN = 0.50              # part de la croissance moyenne que garde le dernier tiers (mesure : rapports/etape1/corrections/pieces.md)
PART_GAIN = 0.50
ECART_MIN, ECART_MAX = 0.05, 0.25
ECART_NUL = 0.05             # écart absolu minimal d'un voisin quand le réglage du champion vaut zéro
CONSTANTES_ADMISES = ("graine", "version")      # seuls nombres entiers qui peuvent ne pas être des réglages
RAISON_MIN = 20              # longueur minimale d'une raison écrite
JOURS_CONTROLE_MIN = 60
NIVEAU_CONTROLE = 0.20
PART_CONTROLE = 0.50
PART_RECOPIEE_MAX = 0.50     # part des trades du contrôle retrouvés à l'identique (sens et prix) dans la recherche
PB = 1e4
MOTIF_REGARD = "contrôle de stabilité de la porte"


def _croissances(gains) -> np.ndarray:
    try:
        g = np.asarray(gains, dtype=np.float64)
    except (TypeError, ValueError, OverflowError) as e:
        raise ValueError(f"gains du jour illisibles : {e}") from None
    if g.ndim != 1:
        raise ValueError("gains du jour illisibles : une suite de nombres est attendue")
    return stats.croissance(g)


def par_periodes(gains, n_blocs: int = N_BLOCS) -> dict:
    try:
        g = _croissances(gains)
    except ValueError as e:
        return {"ok": False, "raison": str(e)}
    n = g.shape[0]
    if n < 2 * n_blocs:
        return {"ok": False, "raison": f"trop peu de journées ({n}) pour {n_blocs} périodes"}
    bords = np.linspace(0, n, n_blocs + 1).astype(int)
    moy = np.array([g[bords[i]:bords[i + 1]].mean() for i in range(n_blocs)])
    part = float((moy > 0).mean())
    pire = float(moy.min())
    fin = float(g[bords[n_blocs - n_blocs // 3]:].mean())
    tient = bool(fin >= PART_FIN * g.mean())
    ok = bool(part >= PART_BLOCS - 1e-12 and g.mean() > 0 and pire >= -abs(float(moy.mean())) and tient)
    return {"ok": ok, "croissance_du_dernier_tiers_pb": fin * PB, "le_dernier_tiers_tient": tient, "croissance_par_periode_pb": [float(x) * PB for x in moy], "part_periodes_gagnantes": part,
            "pire_periode_pb": pire * PB, "croissance_pb": float(g.mean()) * PB, "n_periodes": n_blocs, "n_jours": int(n)}


def niveau_du_controle(rang: int) -> float:
    """Niveau de la borne basse au `rang`-ième regard sur la zone de contrôle (Šidák)."""
    return 1.0 - (1.0 - NIVEAU_CONTROLE) ** (1.0 / max(1, int(rang)))


def zone_controle(gains, croissance_recherche: float, rang: int = 1) -> dict:
    """gains : gains du jour sur la zone de contrôle ; croissance_recherche : croissance moyenne du champion sur la
    zone de recherche (par jour) ; rang : combientième regard sur la zone."""
    try:
        g = _croissances(gains)
    except ValueError as e:
        return {"ok": False, "raison": str(e)}
    if g.shape[0] < JOURS_CONTROLE_MIN:
        return {"ok": False, "raison": f"zone de contrôle trop courte ({g.shape[0]} journées, minimum {JOURS_CONTROLE_MIN})"}
    niveau = niveau_du_controle(rang)
    borne = stats.borne_basse(g, niveau=niveau)
    m = float(g.mean())
    tient = bool(croissance_recherche > 0 and m >= PART_CONTROLE * croissance_recherche)
    return {"ok": bool(borne > 0 and tient), "croissance_pb": m * PB, "rang_du_regard": int(rang), "niveau_de_la_borne": niveau, "borne_basse_pb": borne * PB,
            "croissance_recherche_pb": float(croissance_recherche) * PB,
            "part_de_la_croissance_de_recherche": m / croissance_recherche if croissance_recherche > 0 else None,
            "borne_positive": bool(borne > 0), "garde_la_moitie": tient,
            "part_journees_gagnantes": float((g > 0).mean()), "n_jours": int(g.shape[0])}


def _nombre(v) -> float | None:
    """La valeur se lit-elle comme un nombre ? (un nombre écrit en texte compte : espaces, virgule et signes moins de
    l'imprimerie compris)"""
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        return None
    if isinstance(v, str):
        v = re.sub(r"\s", "", v).replace(",", ".")
        v = re.sub("^[\u2010-\u2015\u2212\ufe63\uff0d]", "-", v)
        try:
            x = float(v)
        except ValueError:
            return None
        return x if np.isfinite(x) else None
    try:
        return float(v)
    except OverflowError:
        return None


def _a_un_chiffre(texte) -> bool:
    return any(c.isnumeric() for c in str(texte))


def _texte_permis(texte: str, racine: Path) -> bool:
    """Un texte qui contient des chiffres sans cacher de réglage : fichier du projet, ou nom d'un indice."""
    from labo import couts
    if texte in couts.config()["symboles"]:
        return True
    try:
        chemin = (racine / texte).resolve()
        return "/" in texte and bool(chemin.suffix) and chemin.is_file() and chemin.is_relative_to(racine.resolve())
    except (OSError, ValueError):
        return False


def reglages_chiffres(config: dict, racine: Path = RACINE) -> tuple[dict, list]:
    """Tous les réglages chiffrés d'un fichier de configuration (clés imbriquées jointes par un point), nombres écrits en
    texte et clés « _nom » compris. Rend (réglages, nombres écartés) : `_constantes` ne peut écarter que des nombres
    entiers dont le nom est dans CONSTANTES_ADMISES ; toute autre déclaration est sans effet.
    Un chiffre caché dans un texte ou dans un nom de clé, un `_constantes` qui n'est pas une liste de noms : réglage de
    valeur « nan », que `reglages_voisins` refuse toujours."""
    config = config if isinstance(config, dict) else {}
    racine = Path(racine)
    brutes = config.get("_constantes")
    declarees = [x for x in brutes if isinstance(x, str)] if isinstance(brutes, (list, tuple)) else []
    reglages: dict[str, float] = {}
    ecartes: list[str] = []

    def parcourir(prefixe: str, v) -> None:
        if isinstance(v, dict):
            for k, x in v.items():
                nom = f"{prefixe}.{k}" if prefixe else str(k)
                if _a_un_chiffre(k):
                    reglages[nom] = float("nan")
                elif prefixe or k != "_constantes":
                    parcourir(nom, x)
        elif isinstance(v, (list, tuple)):
            for i, x in enumerate(v):
                parcourir(f"{prefixe}[{i}]", x)
        elif isinstance(v, str) and _nombre(v) is None:
            if _a_un_chiffre(v) and not _texte_permis(v, racine):
                reglages[prefixe] = float("nan")
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and _nombre(v) is None:
            reglages[prefixe] = float("nan")                  # nombre trop grand pour être lu
        elif _nombre(v) is not None:
            if prefixe in declarees and prefixe.rsplit(".", 1)[-1] in CONSTANTES_ADMISES and isinstance(v, int):
                ecartes.append(prefixe)
            else:
                reglages[prefixe] = _nombre(v)

    parcourir("", config)
    connus = set(reglages) | set(ecartes)
    if brutes is not None and (not isinstance(brutes, (list, tuple)) or any(not isinstance(x, str) or (_a_un_chiffre(x) and x not in connus) for x in brutes)):
        reglages["_constantes"] = float("nan")
    return reglages, ecartes


def _textes(config: dict, racine: Path) -> tuple[dict, dict]:
    """Tous les textes de la configuration (à relire par une personne), et l'empreinte de ceux qui nomment un fichier du projet."""
    textes, fichiers = {}, {}

    def parcourir(prefixe: str, v) -> None:
        for k, x in v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, (list, tuple)) else ():
            parcourir(f"{prefixe}[{k}]" if not isinstance(v, dict) else f"{prefixe}.{k}" if prefixe else str(k), x)
        if isinstance(v, str):
            textes[prefixe] = v[:200]
            if "/" in v and _texte_permis(v, racine):
                fichiers[v] = hashlib.sha256((racine / v).read_bytes()).hexdigest()

    parcourir("", config)
    return textes, fichiers


def _voisin_valide(vc: float, vv: float) -> tuple[bool, str]:
    if not (np.isfinite(vv) and np.isfinite(vc)):
        return False, "valeur non finie"
    if vv == vc:
        return False, "valeur identique à celle du champion"
    if vc == 0:
        return abs(vv) >= ECART_NUL, f"réglage nul : écart de {abs(vv):g} (au moins {ECART_NUL:g})"
    ecart = abs(vv - vc) / abs(vc)
    if float(vc).is_integer() and float(vv).is_integer() and abs(vv - vc) == 1 and ecart >= ECART_MIN - 1e-9:
        return True, "valeur entière d'à côté"
    if ECART_MIN - 1e-9 <= ecart <= ECART_MAX + 1e-9:
        return True, f"écart {100 * ecart:.0f} %"
    return False, f"écart {100 * ecart:.0f} % hors de [5 %, 25 %]"


def _bornes_valides(bornes, noms) -> tuple[dict, list[str]]:
    """{nom: "basse" | "haute"} pour les limites déclarées avec leur raison, et la liste des déclarations refusées."""
    if not bornes:
        return {}, []
    if not isinstance(bornes, dict):
        return {}, ["bornes : un dictionnaire {réglage: {cote, raison}} est attendu"]
    bonnes, refus = {}, []
    for nom, b in bornes.items():
        if nom not in noms:
            refus.append(f"borne de « {nom} » : n'est pas un réglage du champion")
        elif not isinstance(b, dict) or b.get("cote") not in ("basse", "haute"):
            refus.append(f"borne de « {nom} » : écrire {{\"cote\": \"basse\" ou \"haute\", \"raison\": \"...\"}}")
        elif not isinstance(b.get("raison"), str) or len(b["raison"].strip()) < RAISON_MIN:
            refus.append(f"borne de « {nom} » : raison écrite absente ou trop courte")
        else:
            bonnes[nom] = b["cote"]
    return bonnes, refus


def reglages_voisins(champion, voisins: list[dict], reglages: dict | None, bornes: dict | None = None,
                     sans_voisin: str | None = None) -> dict:
    """champion : gains du jour du champion ; voisins : [{parametre, valeur, gains}] sur les mêmes journées ;
    reglages : {nom: valeur du champion} pour TOUS ses réglages chiffrés ; bornes : {nom: {"cote": "basse" | "haute",
    "raison": "..."}}. Un voisin qui a exactement les gains du champion ou d'un autre voisin est refusé."""
    try:
        c0 = _croissances(champion)
        if c0.shape[0] == 0:
            raise ValueError("aucune journée pour le champion")
    except ValueError as e:
        return {"ok": False, "raison": str(e), "n_voisins": 0}
    g0 = float(c0.mean())
    if reglages is None:
        return {"ok": False, "raison": "liste des réglages du champion absente (reglages ou --config-champion)", "n_voisins": 0}
    if not isinstance(reglages, dict):
        return {"ok": False, "raison": "réglages du champion illisibles : un dictionnaire {nom: valeur} est attendu", "n_voisins": 0}
    illisibles = [str(k) for k, v in reglages.items() if _nombre(v) is None]
    if illisibles:
        return {"ok": False, "raison": f"réglages du champion illisibles : {illisibles[:5]}", "n_voisins": 0}
    caches = [str(k) for k, v in reglages.items() if np.isnan(_nombre(v))]
    if caches:
        return {"ok": False, "raison": f"chiffres dans un texte, un nom ou une déclaration, ou nombre non fini : {caches[:8]} ; écrire chaque réglage comme "
                                       "un nombre seul, sous un nom sans chiffre", "n_voisins": 0}
    if not reglages:
        if isinstance(sans_voisin, str) and len(sans_voisin.strip()) >= RAISON_MIN:
            return {"ok": True, "raison": "aucun réglage chiffré : " + sans_voisin.strip(), "n_voisins": 0, "reglages": {}}
        return {"ok": False, "raison": "aucun réglage chiffré et aucune explication (sans_voisin)", "n_voisins": 0}
    raisons_des_bornes = bornes
    bornes, invalides = _bornes_valides(bornes, reglages)
    par_reglage: dict[str, dict] = {}
    lignes = []
    deja_vus = [("champion", c0)]
    for nom, vc in reglages.items():
        par_reglage[nom] = {"valeur_champion": _nombre(vc), "cotes": set(), "tient": True, "borne": bornes.get(nom)}
    if not isinstance(voisins or [], (list, tuple)):
        voisins, invalides = [], invalides + ["liste des voisins illisible"]
    for v in voisins or []:
        if not isinstance(v, dict):
            invalides.append(f"voisin illisible : {str(v)[:60]!r} n'est pas un dictionnaire")
            continue
        nom = str(v.get("parametre"))
        if nom not in par_reglage:
            invalides.append(f"{nom} : n'est pas un réglage du champion")
            continue
        vc = par_reglage[nom]["valeur_champion"]
        try:
            vv = float(v["valeur"])
            cv = _croissances(v["gains"])
        except (KeyError, TypeError, ValueError, OverflowError) as e:
            invalides.append(f"{nom} : voisin illisible ({e})")
            continue
        bon, pourquoi = _voisin_valide(vc, vv)
        if not bon:
            invalides.append(f"{nom}={vv:g} (champion {vc:g}) : {pourquoi}")
            continue
        if cv.shape != c0.shape:
            invalides.append(f"{nom}={vv:g} : {cv.shape[0]} journées au lieu de {c0.shape[0]} (mêmes journées exigées)")
            continue
        copie = next((qui for qui, x in deja_vus if np.allclose(cv, x, rtol=1e-9, atol=1e-15)), None)
        if copie:
            invalides.append(f"{nom}={vv:g} : exactement les gains de « {copie} » (liste recopiée, ou réglage sans effet)")
            continue
        deja_vus.append((f"{nom}={vv:g}", cv))
        gm = float(cv.mean())
        garde = bool(g0 > 0 and gm >= PART_GAIN * g0)
        lignes.append({"parametre": nom, "valeur": vv, "valeur_champion": vc, "croissance_pb": gm * PB, "garde": garde,
                       "perdant": bool(gm < 0), "validite": pourquoi})
        par_reglage[nom]["cotes"].add(-1 if vv < vc else 1)
        par_reglage[nom]["tient"] &= garde
    incomplets = []
    for nom, r in par_reglage.items():
        exiges = {-1, 1}
        if r["borne"] == "basse":
            exiges = {1}
        elif r["borne"] == "haute":
            exiges = {-1}
        if not exiges <= r["cotes"]:
            incomplets.append(nom)
    tiennent = [nom for nom, r in par_reglage.items() if r["tient"] and nom not in incomplets]
    part = len(tiennent) / len(par_reglage)
    perdants = [f"{x['parametre']}={x['valeur']:g}" for x in lignes if x["perdant"]]
    ok = bool(g0 > 0 and not invalides and not incomplets and not perdants and part >= PART_REGLAGES - 1e-12)
    return {"ok": ok, "part_reglages_qui_tiennent": part, "part_voisins_qui_tiennent": float(np.mean([x["garde"] for x in lignes])) if lignes else 0.0,
            "croissance_champion_pb": g0 * PB, "reglages": {k: v["valeur_champion"] for k, v in par_reglage.items()},
            "reglages_sans_les_deux_cotes": incomplets, "reglages_a_une_limite": {k: raisons_des_bornes[k] for k in bornes},
            "reglages_qui_ne_tiennent_pas": sorted(set(par_reglage) - set(tiennent)), "voisins_perdants": perdants,
            "voisins": lignes, "voisins_invalides": invalides, "n_voisins": len(lignes), "n_reglages": len(par_reglage)}


def correction_essais(champion) -> dict:
    """Résultat du champion corrigé du nombre total d'essais (affiché dans le rapport de la porte)."""
    from outils import boucle
    c = boucle.compte_essais()
    try:
        d = stats.sharpe_deflate(_croissances(champion), c["n_essais"], c.get("variance_sharpes"), c.get("jours_des_essais"))
    except ValueError as e:
        return {"erreur": str(e), "n_essais": c["n_essais"]}
    return {"dsr": d.get("dsr"), "sharpe_jour": d.get("sharpe"), "sharpe_du_meilleur_essai_sans_avantage": d.get("sharpe_hasard"),
            "n_essais": c["n_essais"], "regards_controle": c.get("regards_controle"),
            "resiste": bool(d.get("dsr") is not None and np.isfinite(d.get("dsr", np.nan)) and d["dsr"] >= 0.95)}


# ------------------------------------------------------------------ zone de contrôle : rang du regard, copie

def _motif(sha_champion: str, sha_controle: str) -> str:
    return f"champion {sha_champion[:12]} : {MOTIF_REGARD}, liste de contrôle {sha_controle[:12]}"


def rang_du_regard(regards: list, motif: str) -> int:
    """Combientième regard sur la zone de contrôle est celui-ci ? On compte les lectures inscrites jusqu'à la première
    fois où ce jugement (même champion, même liste de contrôle) a été inscrit, lui compris ; s'il ne l'est pas encore,
    il vient après toutes les autres. Pour un même champion : autant de regards que de journées de lecture, ou que de
    listes de contrôle différentes présentées à ce juge si elles sont plus nombreuses. Refaire un autre jour un jugement
    déjà inscrit (la porte le relance) n'est pas un nouveau regard."""
    regards = [r if isinstance(r, dict) else {} for r in regards] if isinstance(regards, list) else []
    premiere = next((i for i, r in enumerate(regards) if r.get("motif") == motif), None)
    a_compter = regards + [{"motif": motif, "quand": scelle._maintenant()}] if premiere is None else regards[:premiere + 1]
    autres, jours, listes = 0, {}, {}
    for r in a_compter:
        texte = str(r.get("motif", ""))
        m = re.search(r"champion ([0-9a-f]{12})", texte)
        if not m:
            autres += 1
            continue
        if MOTIF_REGARD in texte and texte in listes.get(m.group(1), ()):
            continue
        jours.setdefault(m.group(1), set()).add(str(r.get("quand", ""))[:10])
        listes.setdefault(m.group(1), set()).update([texte] if MOTIF_REGARD in texte else [])
    return autres + sum(max(len(jours[c]), len(listes[c])) for c in jours)


def _part_recopiee(controle, recherche) -> float:
    """Part des ordres du contrôle dont le sens et les deux prix se retrouvent à l'identique dans la recherche."""
    cles = ["sens", "prix_entree", "prix_sortie"]
    if len(controle) == 0:
        return 0.0
    vus = set(map(tuple, recherche[cles].astype(float).to_numpy().tolist()))
    return float(np.mean([tuple(x) in vus for x in controle[cles].astype(float).to_numpy().tolist()]))


def _zone(nom: str) -> tuple[str, str]:
    d = scelle._config()[nom]
    return d["debut"], d["fin"]


# ------------------------------------------------------------------ le juge

def _table(x, racine: Path):
    """Liste d'ordres (tableau déjà lu, ou chemin d'un fichier) et empreinte de ce qui a été lu."""
    import pandas as pd
    if isinstance(x, pd.DataFrame):
        return x, score.empreinte_table(x)
    if not isinstance(x, (str, Path)):
        raise ValueError(f"une liste d'ordres est attendue (tableau ou chemin), pas {type(x).__name__} : les gains sont calculés par le juge")
    chemin = racine / x
    return score.lire_table(chemin), hashlib.sha256(chemin.read_bytes()).hexdigest()


def _gains(table, periode, quoi: str, regard=None) -> np.ndarray:
    """Gains du jour calculés par le juge du score ; une liste qu'il refuse est refusée ici."""
    sc = score.calculer(table, periode, detail=True, regard_controle=regard)
    if sc.get("verdict") != "OK":
        raise ValueError(f"{quoi} : le juge du score répond {sc.get('verdict')} {[str(x)[:160] for x in sc.get('raisons', [])[:2]]}")
    return np.asarray(sc["_gains"], dtype=np.float64)


def _periode_de_recherche(periode):
    """Période du champion, vérifiée : toute entière dans la zone de recherche."""
    if not isinstance(periode, (list, tuple)) or not periode:
        raise ValueError("période du champion absente")
    paires = [tuple(periode)] if isinstance(periode[0], str) else [tuple(x) for x in periode]
    d, f = _zone("recherche")
    for p in paires:
        if len(p) != 2 or not all(isinstance(x, str) for x in p):
            raise ValueError(f"période illisible : {p}")
        a, b = (_dt.date.fromisoformat(x) for x in p)
        if not _dt.date.fromisoformat(d) <= a < b <= _dt.date.fromisoformat(f):
            raise ValueError(f"période du champion {p} hors de la zone de recherche [{d}, {f})")
    return paires if len(paires) > 1 else paires[0]


def _voisins_lus(voisins, periode, racine: Path, empreintes_lues: list) -> list:
    """Remplace la liste d'ordres de chaque voisin par ses gains du jour ; un voisin illisible le reste (il sera refusé)."""
    if not isinstance(voisins or [], (list, tuple)):
        return voisins
    lus = []
    for v in voisins or []:
        if not isinstance(v, dict):
            lus.append(v)
            continue
        x = {"parametre": v.get("parametre"), "valeur": v.get("valeur")}
        try:
            table, sha = _table(v.get("table"), racine)
            empreintes_lues.append({**x, "table": str(v["table"]) if isinstance(v["table"], (str, Path)) else None, "sha256": sha})
            x["gains"] = _gains(table, periode, f"voisin {x['parametre']}={x['valeur']}")
        except Exception as e:                                # voisin absent, illisible ou refusé par le juge du score
            x["gains"] = f"{type(e).__name__} : {e}"[:300]
        lus.append(x)
    return lus


def juger(entree: dict, etape: int, noter_regard: bool = True, racine: Path = RACINE) -> dict:
    """Juge la stabilité. `entree` : voir l'en-tête (les listes d'ordres et la configuration peuvent aussi être données
    déjà lues). Même entrée → même verdict. Une pièce absente ou illisible donne un refus écrit, jamais une erreur.
    `noter_regard=False` : vérifier un rapport déjà rendu ; le contrôle est refusé si son regard n'est pas au registre."""
    vide = {"ok": False}
    res = {"juge": "outils/stabilite.py", "etape": etape, "stable": False,
           "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "periodes": vide, "controle": vide, "voisins": vide, "correction_du_nombre_d_essais": None}
    try:
        racine = Path(racine)
        if isinstance(etape, bool) or not isinstance(etape, (int, np.integer)):
            raise ValueError(f"étape illisible : {etape!r}")
        if not isinstance(entree, dict):
            raise ValueError("un dictionnaire est attendu")
        periode = _periode_de_recherche(entree.get("periode"))
        champion, sha = _table(entree.get("champion"), racine)
        res |= {"periode": entree["periode"], "periode_controle": list(_zone("controle")), "sha256_champion": sha}
        gains = _gains(champion, periode, "champion")
    except Exception as e:
        return res | {"raison": f"entrée refusée : {type(e).__name__} : {e}"[:500]}
    res["periodes"] = par_periodes(gains)
    res["controle"] = _juger_controle(entree, champion, sha, float(_croissances(gains).mean()), etape, noter_regard, racine, res)
    res["voisins"] = _juger_voisins(entree, gains, periode, racine, res)
    res["stable"] = bool(res["periodes"]["ok"] and res["controle"]["ok"] and res["voisins"]["ok"])
    try:
        res["correction_du_nombre_d_essais"] = correction_essais(gains)
    except Exception as e:                                    # affichage seulement : un journal abîmé ne change pas le verdict
        res["correction_du_nombre_d_essais"] = {"erreur": f"{type(e).__name__} : {e}"[:200]}
    return res


def _prouver_le_controle(entree: dict, table, regard: tuple, racine: Path, res: dict) -> None:
    """Les décisions du champion, rejouées sur les vrais cours de la zone de contrôle, donnent-elles bien cette liste ?"""
    from outils import rejouer_ticks, temoin
    symbole, d = entree.get("symbole"), entree.get("decisions_controle")
    if not isinstance(symbole, str) or d is None:
        raise ValueError("« symbole » et « decisions_controle » sont exigés : le juge rejoue les décisions sur les cours de la zone de contrôle")
    if isinstance(d, (str, Path)):
        res["sha256_decisions_controle"] = hashlib.sha256((racine / d).read_bytes()).hexdigest()
        d = rejouer_ticks.lire_decisions(racine / d)
    ordres, fraction = d
    refus, _ = temoin.lier(symbole, _zone("controle"), {"controle": (ordres, fraction, table)}, motif=regard[1], regard_controle=regard)
    if refus["controle"]:
        raise ValueError(f"liste de contrôle refusée : {refus['controle']}")


def _juger_controle(entree: dict, champion, sha: str, g0: float, etape: int, noter_regard: bool, racine: Path, res: dict) -> dict:
    infos: dict = {}
    try:
        table, sha_c = _table(entree.get("controle"), racine)
        res["sha256_controle"], res["symbole"] = sha_c, entree.get("symbole")
        motif = _motif(sha, sha_c)
        regard = (int(etape), motif, sha)
        regards = scelle.lire_registre().get("regards_controle") or []
        # le regard est inscrit AVANT de juger ; le même jugement à la même étape n'est pas un nouveau regard
        if noter_regard and not any(isinstance(r, dict) and r.get("motif") == motif and r.get("etape") == int(etape) for r in regards):
            scelle.noter_regard_controle(*regard, plages={"liste de contrôle": [(scelle.debut_controle(), scelle.debut_scelle())]})
            regards = scelle.lire_registre()["regards_controle"]
        infos |= {"motif_du_regard": motif, "regard_inscrit": any(isinstance(r, dict) and r.get("motif") == motif for r in regards)}
        if not infos["regard_inscrit"]:
            return infos | {"ok": False, "raison": "regard sur la zone de contrôle non inscrit au registre : liste non jugée"}
        rang = rang_du_regard(regards, motif)
        part = _part_recopiee(table, champion)
        infos["part_recopiee_de_la_recherche"] = part
        if part > PART_RECOPIEE_MAX:
            return infos | {"ok": False, "rang_du_regard": rang, "raison": f"{100 * part:.0f} % des ordres de la zone de contrôle ont le sens et les prix d'un ordre de la recherche : liste recopiée"}
        gains = _gains(table, _zone("controle"), "liste de la zone de contrôle", regard)
        _prouver_le_controle(entree, table, regard, racine, res)
        return zone_controle(gains, g0, rang) | infos | {"memes_ordres_que_ses_decisions": True}
    except Exception as e:
        return infos | {"ok": False, "raison": f"{type(e).__name__} : {e}"[:500]}


def _juger_voisins(entree: dict, gains: np.ndarray, periode, racine: Path, res: dict) -> dict:
    try:
        config = entree.get("config_champion")
        if isinstance(config, (str, Path)):
            brut = (racine / config).read_bytes()
            res["sha256_config_champion"] = hashlib.sha256(brut).hexdigest()
            config = json.loads(brut)
        if not isinstance(config, dict):
            raise ValueError("fichier de configuration du champion absent ou illisible (config_champion)")
        reglages, constantes = reglages_chiffres(config, racine)
        textes, fichiers = _textes(config, racine)
        lues: list = []
        v = reglages_voisins(gains, _voisins_lus(entree.get("voisins"), periode, racine, lues), reglages, entree.get("bornes"),
                             entree.get("sans_voisin"))
        v |= {"textes_de_la_configuration": textes, "fichiers_de_la_configuration": fichiers}
        declarees = config.get("_constantes") if isinstance(config.get("_constantes"), (list, tuple)) else []
        return v | {"nombres_declares_constants": constantes, "constantes_refusees": [str(x) for x in declarees if str(x) not in constantes],
                    "tables_des_voisins": lues}
    except Exception as e:
        return {"ok": False, "raison": f"{type(e).__name__} : {e}"[:500], "n_voisins": 0}


def juger_fichiers(entree: Path, etape: int, noter_regard: bool = True, racine: Path = RACINE, **remplace) -> dict:
    """Juge un fichier d'entrée. Pour vérifier un rapport : même fichier, même étape, `noter_regard=False` → même verdict
    (`stable`, `periodes`, `controle`, `voisins`)."""
    sha = None
    try:
        brut = Path(entree).read_bytes()
        sha = hashlib.sha256(brut).hexdigest()
        lu = json.loads(brut)
        lu = lu | {k: v for k, v in remplace.items() if v is not None} if isinstance(lu, dict) else lu
    except Exception as e:
        return juger(None, etape, noter_regard, racine) | {"sha256_entree": sha, "raison": f"entrée refusée : {type(e).__name__} : {e}"[:500]}
    return juger(lu, etape, noter_regard, racine) | {"sha256_entree": sha}


def main() -> int:
    from outils import empreintes
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--entree", required=True)
    a.add_argument("--sortie", required=True)
    a.add_argument("--etape", type=int, required=True)
    a.add_argument("--config-champion", default=None, help="fichier de configuration du champion (remplace celui de l'entrée)")
    a.add_argument("--champion", default=None, help="liste d'ordres du champion (remplace celle de l'entrée)")
    x = a.parse_args()
    res = juger_fichiers(Path(x.entree), x.etape, champion=x.champion, config_champion=x.config_champion)
    res["empreinte_juges"] = empreintes.empreinte_globale()
    Path(x.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(x.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print("STABLE" if res["stable"] else "PAS STABLE", json.dumps({k: res[k]["ok"] for k in ("periodes", "controle", "voisins")}), res.get("raison") or "")
    return 0 if res["stable"] else 1


if __name__ == "__main__":
    sys.exit(main())
