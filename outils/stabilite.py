"""JUGE — stabilité d'un résultat (§5, porte, ligne 4) : il tient sur plusieurs périodes ET avec des réglages voisins.

Trois contrôles, tous exigés. La mesure est la croissance du capital réinvesti (moyenne de log(1 + gain du jour)),
comme pour le score.

  PÉRIODES   les journées testées (zone de recherche, hors échantillon) sont coupées en N_BLOCS blocs consécutifs
             de même taille ; la croissance doit être > 0 dans au moins PART_BLOCS des blocs, et le pire bloc ne
             doit pas perdre plus que ce que gagne le bloc moyen (pas de période qui efface tout).
  CONTRÔLE   sur la zone de contrôle (jamais utilisée pour régler) : au moins 60 journées, une borne basse à 20 %
             positive, ET une croissance au moins égale à la moitié de celle de la zone de recherche (un résultat
             qui s'effondre dès qu'il sort des données où il a été cherché est refusé).
             Chaque regard est compté (outils/scelle.py) et entre dans la correction du nombre d'essais.
  VOISINS    pour CHAQUE réglage chiffré du champion, on teste une valeur un peu plus basse ET une un peu plus haute
             (écart de 5 % à 25 % ; pour un réglage entier, la valeur d'à côté si elle représente au moins 5 %),
             sur les mêmes journées que le champion. Un réglage « tient » si ses deux voisins gardent au moins la
             moitié de la croissance du champion. Il faut : les deux côtés testés pour chaque réglage, au moins
             PART_REGLAGES des réglages qui tiennent, et aucun voisin perdant : on est sur un plateau, pas sur un pic.
             La liste des réglages est extraite par ce script du fichier de configuration du champion (toutes les
             valeurs chiffrées) ; « sans_voisin » n'est accepté que si cette extraction ne trouve aucun réglage.

Le rapport affiche aussi le résultat corrigé du nombre total d'essais (Deflated Sharpe Ratio, compteur automatique).

Entrée : un fichier JSON
    {"champion": [gain de chaque jour], "controle": [gain de chaque jour de la zone de contrôle],
     "voisins": [{"parametre": "tp", "valeur": 10, "gains": [...]}, ...],
     "reglages": {"tp": 12, ...}  (ou --config-champion fichier.json),
     "bornes": {"pause_s": "basse"}  (réglage collé à une limite : un seul côté possible, écrit dans le rapport),
     "sans_voisin": "raison écrite si le champion n'a aucun réglage chiffré"}

    python outils/stabilite.py --entree rapports/etape5/stabilite_entree.json --sortie rapports/etape5/stabilite.json --etape 5
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import scelle, stats  # noqa: E402

N_BLOCS = 6
PART_BLOCS = 2.0 / 3.0
PART_REGLAGES = 0.75
PART_GAIN = 0.50
ECART_MIN, ECART_MAX = 0.05, 0.25
JOURS_CONTROLE_MIN = 60
NIVEAU_CONTROLE = 0.20
PART_CONTROLE = 0.50
PB = 1e4
MOTIF_REGARD = "contrôle de stabilité de la porte"


def _croissances(gains) -> np.ndarray:
    return stats.croissance(np.asarray(gains, dtype=np.float64))


def par_periodes(gains, n_blocs: int = N_BLOCS) -> dict:
    g = _croissances(gains)
    n = g.shape[0]
    if n < 2 * n_blocs:
        return {"ok": False, "raison": f"trop peu de journées ({n}) pour {n_blocs} périodes"}
    bords = np.linspace(0, n, n_blocs + 1).astype(int)
    moy = np.array([g[bords[i]:bords[i + 1]].mean() for i in range(n_blocs)])
    part = float((moy > 0).mean())
    pire = float(moy.min())
    ok = bool(part >= PART_BLOCS - 1e-12 and g.mean() > 0 and pire >= -abs(float(moy.mean())))
    return {"ok": ok, "croissance_par_periode_pb": [float(x) * PB for x in moy], "part_periodes_gagnantes": part,
            "pire_periode_pb": pire * PB, "croissance_pb": float(g.mean()) * PB, "n_periodes": n_blocs, "n_jours": int(n)}


def zone_controle(gains, croissance_recherche: float) -> dict:
    """gains : gains du jour sur la zone de contrôle ; croissance_recherche : croissance moyenne du champion sur la
    zone de recherche (par jour)."""
    try:
        g = _croissances(gains)
    except ValueError as e:
        return {"ok": False, "raison": str(e)}
    if g.shape[0] < JOURS_CONTROLE_MIN:
        return {"ok": False, "raison": f"zone de contrôle trop courte ({g.shape[0]} journées, minimum {JOURS_CONTROLE_MIN})"}
    borne = stats.borne_basse(g, niveau=NIVEAU_CONTROLE)
    m = float(g.mean())
    tient = bool(croissance_recherche > 0 and m >= PART_CONTROLE * croissance_recherche)
    return {"ok": bool(borne > 0 and tient), "croissance_pb": m * PB, "borne_basse_20pct_pb": borne * PB,
            "croissance_recherche_pb": float(croissance_recherche) * PB,
            "part_de_la_croissance_de_recherche": m / croissance_recherche if croissance_recherche > 0 else None,
            "borne_positive": bool(borne > 0), "garde_la_moitie": tient,
            "part_journees_gagnantes": float((g > 0).mean()), "n_jours": int(g.shape[0])}


def reglages_chiffres(config: dict) -> tuple[dict, list]:
    """Tous les réglages chiffrés d'un fichier de configuration (clés imbriquées jointes par un point).
    Les clés qui commencent par « _ » sont ignorées ; la liste `_constantes` (noms complets) désigne des nombres
    qui ne sont pas des réglages (graine, version) : ils sont écartés mais écrits dans le rapport."""
    constantes = [str(x) for x in (config.get("_constantes") or [])]
    reglages: dict[str, float] = {}

    def parcourir(prefixe: str, v) -> None:
        if isinstance(v, bool) or v is None or isinstance(v, str):
            return
        if isinstance(v, (int, float)):
            if prefixe not in constantes:
                reglages[prefixe] = float(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                if not str(k).startswith("_"):
                    parcourir(f"{prefixe}.{k}" if prefixe else str(k), x)
        elif isinstance(v, (list, tuple)):
            for i, x in enumerate(v):
                parcourir(f"{prefixe}[{i}]", x)

    parcourir("", config)
    return reglages, [c for c in constantes]


def _voisin_valide(vc: float, vv: float) -> tuple[bool, str]:
    if vv == vc:
        return False, "valeur identique à celle du champion"
    if vc == 0:
        return True, "réglage nul : toute valeur non nulle est un voisin"
    ecart = abs(vv - vc) / abs(vc)
    if float(vc).is_integer() and float(vv).is_integer() and abs(vv - vc) == 1 and ecart >= ECART_MIN - 1e-9:
        return True, "valeur entière d'à côté"
    if ECART_MIN - 1e-9 <= ecart <= ECART_MAX + 1e-9:
        return True, f"écart {100 * ecart:.0f} %"
    return False, f"écart {100 * ecart:.0f} % hors de [5 %, 25 %]"


def reglages_voisins(champion, voisins: list[dict], reglages: dict | None, bornes: dict | None = None,
                     sans_voisin: str | None = None) -> dict:
    """champion : gains du jour du champion ; voisins : [{parametre, valeur, gains}] sur les mêmes journées ;
    reglages : {nom: valeur du champion} pour TOUS ses réglages chiffrés ; bornes : {nom: "basse" | "haute"}."""
    try:
        c0 = _croissances(champion)
    except ValueError as e:
        return {"ok": False, "raison": str(e), "n_voisins": 0}
    g0 = float(c0.mean())
    if reglages is None:
        return {"ok": False, "raison": "liste des réglages du champion absente (reglages ou --config-champion)", "n_voisins": 0}
    if not reglages:
        if sans_voisin and len(sans_voisin.strip()) >= 20:
            return {"ok": True, "raison": "aucun réglage chiffré : " + sans_voisin.strip(), "n_voisins": 0, "reglages": {}}
        return {"ok": False, "raison": "aucun réglage chiffré et aucune explication (sans_voisin)", "n_voisins": 0}
    bornes = bornes or {}
    par_reglage: dict[str, dict] = {}
    invalides, lignes = [], []
    for nom, vc in reglages.items():
        par_reglage[nom] = {"valeur_champion": float(vc), "cotes": set(), "tient": True, "borne": bornes.get(nom)}
    for v in voisins or []:
        nom = str(v.get("parametre"))
        if nom not in par_reglage:
            invalides.append(f"{nom} : n'est pas un réglage du champion")
            continue
        vc = par_reglage[nom]["valeur_champion"]
        try:
            vv = float(v["valeur"])
            cv = _croissances(v["gains"])
        except (KeyError, TypeError, ValueError) as e:
            invalides.append(f"{nom} : voisin illisible ({e})")
            continue
        bon, pourquoi = _voisin_valide(vc, vv)
        if not bon:
            invalides.append(f"{nom}={vv:g} (champion {vc:g}) : {pourquoi}")
            continue
        if cv.shape != c0.shape:
            invalides.append(f"{nom}={vv:g} : {cv.shape[0]} journées au lieu de {c0.shape[0]} (mêmes journées exigées)")
            continue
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
            "reglages_sans_les_deux_cotes": incomplets, "reglages_a_une_limite": {k: v for k, v in bornes.items() if k in par_reglage},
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


def juger(entree: dict, etape: int, noter_regard: bool = True) -> dict:
    try:
        p = par_periodes(entree["champion"])
        g0 = float(_croissances(entree["champion"]).mean())
    except (KeyError, ValueError) as e:
        p, g0 = {"ok": False, "raison": f"gains du champion illisibles : {e}"}, float("nan")
    if noter_regard:
        scelle.noter_regard_controle(etape, MOTIF_REGARD)
    c = zone_controle(entree.get("controle", []), g0) if np.isfinite(g0) else {"ok": False, "raison": "champion illisible"}
    reglages = entree.get("reglages")
    constantes = []
    if reglages is None and isinstance(entree.get("config_champion"), dict):
        reglages, constantes = reglages_chiffres(entree["config_champion"])
    v = reglages_voisins(entree.get("champion", []), entree.get("voisins", []), reglages, entree.get("bornes"),
                         entree.get("sans_voisin"))
    v["nombres_declares_constants"] = constantes
    return {"juge": "outils/stabilite.py", "etape": int(etape),
            "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "stable": bool(p["ok"] and c["ok"] and v["ok"]), "periodes": p, "controle": c, "voisins": v,
            "correction_du_nombre_d_essais": correction_essais(entree["champion"]) if p.get("n_jours") else None}


def main() -> int:
    from outils import empreintes
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--entree", required=True)
    a.add_argument("--sortie", required=True)
    a.add_argument("--etape", type=int, required=True)
    a.add_argument("--config-champion", default=None, help="fichier de configuration du champion : ses réglages chiffrés en sont extraits")
    a.add_argument("--champion", default=None, help="fichier du champion (son empreinte est notée dans le rapport)")
    x = a.parse_args()
    brut = Path(x.entree).read_bytes()
    entree = json.loads(brut)
    if x.config_champion:
        entree.pop("reglages", None)
        entree["config_champion"] = json.loads(Path(x.config_champion).read_text(encoding="utf-8"))
    res = juger(entree, x.etape)
    res["sha256_entree"] = hashlib.sha256(brut).hexdigest()
    res["empreinte_juges"] = empreintes.empreinte_globale()
    if x.config_champion:
        res["sha256_config_champion"] = hashlib.sha256(Path(x.config_champion).read_bytes()).hexdigest()
    if x.champion:
        res["sha256_champion"] = hashlib.sha256(Path(x.champion).read_bytes()).hexdigest()
    Path(x.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(x.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print("STABLE" if res["stable"] else "PAS STABLE", json.dumps({k: res[k]["ok"] for k in ("periodes", "controle", "voisins")}))
    return 0 if res["stable"] else 1


if __name__ == "__main__":
    sys.exit(main())
