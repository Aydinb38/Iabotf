"""JUGE — la porte entre deux étapes (§5). `python outils/porte.py <numéro>` affiche chaque ligne et renvoie 0
seulement si tout est vrai, ou si la « limite atteinte » du §2 est prouvée. `--sans-enregistrer` : rien n'est écrit.

LA PORTE NE CROIT PAS LES PIÈCES, ELLE RELANCE LES JUGES. Aux étapes 2 à 8 elle appelle elle-même, sur le champion de la
fiche `champion.json`, le juge du score, la comparaison du tour couronné, le témoin au hasard, la causalité, le rejeu au
tick, la stabilité et la reproductibilité. Les rapports écrits à côté (temoin.json, causalite.json, rejeu_ticks.json,
stabilite.json, reproductibilite.json) ne servent qu'au lecteur : absents, rien ne manque ; présents et contraires à la
relance (autre verdict, autre champion, autres juges, autre script), la ligne est fausse et le dit.

LA FICHE DU CHAMPION, rapports/etape<N>/champion.json, écrite par le script de l'étape (jamais par la porte). Une fiche
incomplète est refusée, avec ce qui manque :
    {"etape": 5,
     "commit": "<40 caractères>"            commit qui contient le générateur et la configuration, tels qu'ils sont ici,
     "symbole": "USTEC"                     nom du laboratoire,
     "periode": ["2021-01-01", "2025-12-01"]   la période jugée par la machine à boucles (ou une liste de périodes),
     "champion": "rapports/.../ordres.parquet", "sha256_champion": "..."    la liste couronnée (« table » de etat.json),
     "decisions": "rapports/.../decisions.npz", "sha256_decisions": "..."   ses décisions (outils/rejouer_ticks.lire_decisions),
     "scenario": "base", "latence_ms": 250, "max_positions": 1              réglages du moteur (ceux de référence),
     "generateur": "labo.experiences.x:decider"                             ce qui refabrique les décisions (outils/causalite.py),
     "config_champion": "rapports/.../config.json"                          tous ses réglages chiffrés,
     "voisins": [{"parametre": "tp", "valeur": 10, "table": "rapports/.../tp_10.parquet"}, ...],
     "bornes": {"pause_s": {"cote": "basse", "raison": "..."}}, "sans_voisin": null,
     "controle": "rapports/.../controle.parquet", "decisions_controle": "rapports/.../controle.npz"   zone de contrôle,
     "relances": [{"commande": "python ... {sortie}", "enregistre": "rapports/.../ordres.parquet"}, ...]}
« relances » couvre au moins la liste du champion, la liste de contrôle et chaque liste de voisin, ainsi que les pièces
chiffrées de l'étape (sauf raison écrite, voir plus bas). La fiche sert telle quelle d'entrée à outils/stabilite.py.

ÉTAPES D'OPTIMISATION (2 à 8). « Tour jugé » : tour fermé où la décision du juge sur un candidat est inscrite.
  0. Porte précédente  la porte n − 1 est relue « par liens » : son fichier est celui de git, les juges sont les mêmes, ses
                       journaux et le score de son champion sont recalculés ; l'étape n'a pas commencé avant elle.
  1. Alternatives      au moins MIN_TOURS tours jugés et MIN_FAMILLES familles d'idées vraiment différentes.
  2. Plateau           les PLATEAU_TOURS derniers tours jugés (au moins PLATEAU_FAMILLES familles) n'améliorent plus le score.
                       Ni le point de départ, ni un tour sans candidat, ni une comparaison hors de portée n'y comptent ; un
                       progrès refusé par le chercheur, ou un tour ouvert, rend la ligne fausse.
  3. Défi              defi.json : un sous-agent neuf a cherché mieux ou une erreur APRÈS le dernier couronnement ; chacune de
                       ses propositions a son tour fermé (ou une raison écrite) ; chaque erreur est corrigée ou réfutée.
  4. Stabilité         outils/stabilite.py relancé ; le regard sur la zone de contrôle n'est inscrit qu'une fois.
  5. Reproductibilité  outils/reproduire.py relancé. Rien d'autre ne doit tourner dans le projet pendant ce temps.
  6. Juges intacts     empreintes inchangées, compteur des essais jamais diminué.
  7. Nombre d'essais   le champion résiste à la correction du nombre de variantes de l'étape, lu dans le compteur.
  + champion lié au journal des boucles, comparaison refaite, essais tous inscrits, témoin, causalité (recherche et
    contrôle), rejeu au tick, journaux jamais raccourcis, données gelées, et les pièces propres à l'étape.

PIÈCES PROPRES. Chaque pièce .json porte `empreinte_juges` et `sha256_champion`, et figure dans « relances », ou explique dans
`non_relancee` (40 caractères au moins) pourquoi la refaire est trop long. Contenu attendu : voir PIECES.

LIMITE ATTEINTE (§2) : rapports/etape<N>/limite_atteinte.json {"lignes": [...], "explication": "...", "preuves": [...]}
permet de passer si seules des lignes négociables restent fausses après LIMITE_TOURS tours jugés dans LIMITE_FAMILLES
familles. Chaque preuve est le rapport d'un tour jugé de l'étape. Jamais négociables : la porte précédente, le défi, un tour
ouvert, un progrès caché, la causalité, le témoin, le rejeu au tick, la reproductibilité, les juges, les journaux, les essais.

ÉTAPES 1, 9, 10, 11 : listes de preuves propres (voir les fonctions ci-dessous).

Une porte franchie est consignée dans rapports/portes/porte_<N>.json, à enregistrer dans git. Une porte qui se referme
réécrit son fichier (« franchie » : false).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import boucle, empreintes  # noqa: E402

MIN_TOURS, MIN_FAMILLES = 5, 3
PLATEAU_TOURS, PLATEAU_FAMILLES = 5, 3
LIMITE_TOURS, LIMITE_FAMILLES = 12, 4
RAISON_MIN = 40                                  # caractères d'une raison écrite
N_PIEGES_MIN = 60
N_COUPES_MIN = 50
SEUIL_DSR = 0.95                                 # le même que outils/verdict_final.py
ETAPES_OPTIMISATION = (2, 3, 4, 5, 6, 7, 8)
INDICES_FUSION = ["NAS100", "US500", "US30", "GER40", "UK100", "FRA40", "EUSTX50", "AUS200", "JP225", "HK50",
                  "NETH25", "CA60", "E35", "CHINAH"]
CHAMPS_INDICE = ["symbole_fusion", "devise", "taille_contrat", "point", "valeur_tick", "lot_min", "pas_lot", "lot_max",
                 "levier_par_entite", "heures", "pause", "swap_long", "swap_court", "triple_swap", "stops_level",
                 "spread_moyen_annonce", "commission", "sources", "a_verifier"]
EPREUVES_ANTIBUG = ["compilation_vierge", "predictions_ia_mt5_python", "trades_ex5_et_moteur", "test_complet_sans_erreur",
                    "coupure_et_redemarrage", "marche_ferme_spread_gap_refus", "capital_lot_marge", "graphique_double_suffixe_mode",
                    "fonctionnement_prolonge"]
# Liste fermée : le testeur d'ordres de MT5 et le graphique en direct refusent de démarrer sans le compte du propriétaire
# (rapports/etape1/verif_mt5.json). La compilation, les prédictions de l'IA et les refus (marché fermé, spread, lot, marge) se
# provoquent sans compte, en mode calculs mathématiques avec des valeurs fabriquées : ils doivent avoir leur preuve.
EPREUVES_DU_PROPRIETAIRE = ("trades_ex5_et_moteur", "test_complet_sans_erreur", "coupure_et_redemarrage",
                            "graphique_double_suffixe_mode", "fonctionnement_prolonge")
REUSSI, PROPRIETAIRE = "REUSSI", "A_FAIRE_PAR_LE_PROPRIETAIRE"
REFUS_SANS_COMPTE = "account is not specified"
SHA = re.compile(r"[0-9a-f]{64}")
INSTANT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")


class Refus(Exception):
    """Une ligne de la porte est fausse, pour la raison donnée."""


# ------------------------------------------------------------------ outils
def _json(chemin: Path):
    try:
        return json.loads(Path(chemin).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None


def _dict(chemin: Path) -> dict:
    """Le contenu d'un fichier JSON, ou {} s'il est absent, illisible ou d'une autre forme."""
    j = _json(chemin)
    return j if isinstance(j, dict) else {}


def _liste(x) -> list[dict]:
    """Les dictionnaires d'une liste ; [] si ce n'est pas une liste faite seulement de dictionnaires."""
    return x if isinstance(x, list) and all(isinstance(v, dict) for v in x) else []


def _nombre(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _sha(chemin: Path) -> str | None:
    try:
        return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()
    except OSError:
        return None


def _exiger(ok, raison: str) -> None:
    if not ok:
        raise Refus(raison)


def _ligne(nom: str, ok: bool, detail: str, negociable: bool = True, mention: str | None = None) -> dict:
    return {"ligne": nom, "ok": bool(ok), "detail": str(detail), "negociable": bool(negociable), "mention": mention}


def _juger(nom: str, f, negociable: bool = True) -> dict:
    """Une ligne de la porte. `f` rend le détail (ligne vraie), ou (ok, détail[, mention]) ; un refus ou une entrée mal formée
    rend la ligne fausse avec sa raison : rien ne fait planter la porte."""
    try:
        r = f()
        r = r if isinstance(r, tuple) else (True, r)
        return _ligne(nom, r[0] is True, r[1], negociable, r[2] if len(r) > 2 else None)
    except Refus as e:
        return _ligne(nom, False, str(e), negociable)
    except (Exception, SystemExit) as e:  # noqa: BLE001 — une pièce illisible rend la ligne fausse
        return _ligne(nom, False, f"entrée illisible ou mal formée : {type(e).__name__} : {e}"[:400], negociable)


def _texte(x, mini: int = 1) -> bool:
    return isinstance(x, str) and len(x.strip()) >= mini


def _fichier(rel, racine: Path) -> Path | None:
    """Le fichier `rel` du projet s'il existe et n'est pas vide."""
    if not _texte(rel):
        return None
    f = Path(racine) / rel
    try:
        dedans = f.resolve().is_relative_to(Path(racine).resolve()) or f.is_relative_to(Path(racine))
        return f if dedans and ".." not in Path(rel).parts and f.is_file() and f.read_bytes().strip() else None
    except (OSError, ValueError):
        return None


def _existe(rel, racine: Path) -> bool:
    return _fichier(rel, racine) is not None


def _git(racine: Path, *args: str) -> tuple[int, bytes]:
    r = subprocess.run(["git", *args], cwd=racine, capture_output=True)
    return r.returncode, r.stdout


def _commit(racine: Path) -> str:
    code, sortie = _git(racine, "rev-parse", "HEAD")
    return sortie.decode().strip() if code == 0 else ""


def _dans_l_histoire(commit, racine: Path) -> bool:
    return isinstance(commit, str) and bool(re.fullmatch(r"[0-9a-f]{40}", commit)) and _git(racine, "merge-base", "--is-ancestor", commit, "HEAD")[0] == 0


def _porte_enregistree(n: int, racine: Path) -> dict:
    return _dict(Path(racine) / "rapports" / "portes" / f"porte_{n}.json")


def _versions_de_porte(n: int, racine: Path) -> list[tuple[str, dict]]:
    """(commit, contenu) des versions de porte_<n>.json gardées dans git et qui disent « franchie », de la plus récente à la plus ancienne."""
    versions = []
    for commit, octets in empreintes.versions_git(Path(racine) / "rapports" / "portes" / f"porte_{n}.json"):
        try:
            j = json.loads(octets)
        except ValueError:
            continue
        if isinstance(j, dict) and j.get("franchie") is True and j.get("juge") == "outils/porte.py" and INSTANT.fullmatch(str(j.get("quand"))):
            versions.append((commit, j))
    return versions


# ------------------------------------------------------------------ lignes communes à toutes les portes
def _registres(racine: Path) -> list[Path]:
    from outils import essais, scelle
    return [scelle.REGISTRE, boucle.JOURNAL, essais.JOURNAL, racine / "docs" / "EMPREINTES.json", racine / "docs" / empreintes.NOM_DONNEES]


def _registres_prolonges(n: int, racine: Path):
    """Les registres et journaux prolongent leurs versions de git ; dès l'étape 2 ils y sont tous enregistrés."""
    defauts, vus = [], 0
    for f in _registres(racine):
        g = empreintes.prolonge_git(f)
        vus += g["versions"]
        if not g["prolonge"]:
            defauts.append(f"{f.name} ({f.parent.name}) : {g['raison']}")
        elif n >= 2 and not (g["existe"] and g["connu"]):
            defauts.append(f"{f.name} ({f.parent.name}) : absent, ou jamais enregistré dans git")
    if n >= 2:
        defauts += _ecarts_de_l_etat()
    return not defauts, " ; ".join(defauts) if defauts else f"{vus} versions de git relues, aucune n'est contredite"


def _couronnes(etape: int) -> list[dict]:
    return [t for t in _tours(etape) if t.get("verdict") in ("AMÉLIORÉ", boucle.DEPART)]


CHAMPS_DU_CHAMPION = {"tour": "id", "sha256": "sha256_candidat", "empreinte_table": "empreinte_table", "verdict": "verdict",
                      "score_mesure": "score_mesure", "score": "score_apres", "periode": "periode"}


def _ecarts_de_l_etat() -> list[str]:
    """etat.json ne dit rien de plus que le journal : le champion de chaque étape est son dernier tour couronné."""
    champions, ecarts = boucle.lire_etat()["champions"], []
    for n in sorted({t["etape"] for t in boucle.lire_journal()} | {int(k) for k in champions if str(k).isdigit()}):
        dernier, c = (_couronnes(n) or [None])[-1], champions.get(str(n))
        if (dernier is None) != (c is None):
            ecarts.append(f"etat.json, étape {n} : " + ("champion sans tour couronné au journal" if c else "champion du journal absent"))
        elif c is not None:
            faux = [a for a, b in CHAMPS_DU_CHAMPION.items() if c.get(a) != dernier.get(b)]
            ecarts += [f"etat.json, étape {n} : {', '.join(faux)} ne sont pas ceux du tour {dernier['id']}"] if faux else []
    return ecarts


def _donnees_gelees(racine: Path, complet: bool):
    d = empreintes.verifier_donnees(racine, racine / "docs" / empreintes.NOM_DONNEES, complet=complet)
    defauts = d["absents"] + d["changes"] + d["nouveaux"]
    return d["intacts"], (f"{d['n_fichiers']} fichiers gelés, " + ("contenus relus" if complet else "tailles") + f" ; écarts : {defauts[:5] or 'aucun'} {d['raison']}").strip()


def _essais_jamais_diminues(racine: Path) -> tuple[bool, str]:
    """Le compteur automatique des essais ne peut que monter : on le compare au compte noté à chaque porte franchie
    (un journal des essais effacé ou raccourci rendrait la correction du nombre d'essais trop douce)."""
    actuel = int(boucle.compte_essais()["n_essais"])
    notes = [_dict(f).get("essais") for f in sorted((racine / "rapports" / "portes").glob("porte_*.json"))]
    notes = [x.get("n_essais") for x in notes if isinstance(x, dict)]
    plus_haut = max([int(x) for x in notes if _nombre(x)], default=0)
    return actuel >= plus_haut, f"{actuel} essais comptés (plus haut compte noté à une porte : {plus_haut})"


def _juges_intacts(racine: Path, essais: bool = True):
    v = empreintes.verifier(racine, racine / "docs" / "EMPREINTES.json")
    ok, detail = _essais_jamais_diminues(racine) if essais else (True, "")
    return v["intacts"] and ok, f"empreintes intactes : {v['intacts']} ; gelées : {v['geles']} ; écarts : {v['ecarts'] or 'aucun'} ; regels notés : {v.get('regels', 0)} ; {detail}"


def _communes(n: int, racine: Path, liens: bool) -> list[dict]:
    complet = n in (1, 10, 11) and not liens
    return [_juger("Registres et journaux prolongent leurs versions de git", lambda: _registres_prolonges(n, racine), False),
            _juger("Données de marché identiques à celles du gel", lambda: _donnees_gelees(racine, complet), False)]


# ------------------------------------------------------------------ chaîne des portes
def _relire_porte(n: int, racine: Path) -> list[dict]:
    """La porte n, relue par ses liens (`evaluer(n, liens=True)`), et ses lignes encore fausses."""
    fichier = racine / "rapports" / "portes" / f"porte_{n}.json"
    j = _porte_enregistree(n, racine)
    _exiger(j, f"porte_{n}.json absent ou illisible : la porte {n} n'a jamais été franchie")
    _exiger(j.get("franchie") is True and j.get("juge") == "outils/porte.py" and j.get("etape") == n, f"porte_{n}.json ne dit pas « franchie »")
    _exiger(j.get("empreinte_juges") == empreintes.empreinte_globale(racine), f"la porte {n} a été franchie avec d'autres juges : la repasser")
    _exiger(empreintes.tete_git(fichier) == fichier.read_bytes(), f"porte_{n}.json n'est pas celui enregistré dans git")
    _exiger(_dans_l_histoire(j.get("commit"), racine), f"porte_{n}.json cite un commit inconnu de cette branche ({j.get('commit')})")
    r = evaluer(n, racine, liens=True)
    limite = j.get("limite_atteinte") if isinstance(j.get("limite_atteinte"), dict) else {}
    excusees = set(limite.get("lignes") or []) if r["limite_atteinte"] else set()
    return [x for x in r["lignes"] if not x["ok"] and x["ligne"] not in excusees]


def _porte_precedente(n: int, racine: Path):
    fausses = _relire_porte(n - 1, racine)
    _exiger(not fausses, f"porte {n - 1} relue par ses liens : " + " ; ".join(f"{x['ligne']} — {x['detail'][:160]}" for x in fausses[:3]))
    debuts = [t["debut"] for t in _tours(n)] if n in ETAPES_OPTIMISATION else []
    if debuts:
        premiere = min(x["quand"] for x in [_porte_enregistree(n - 1, racine), *(j for _, j in _versions_de_porte(n - 1, racine))])
        _exiger(min(debuts) >= premiere, f"l'étape {n} a commencé ({min(debuts)}) avant que la porte {n - 1} soit franchie ({premiere})")
    return f"porte {n - 1} franchie avec les juges actuels, relue par ses liens"


# ------------------------------------------------------------------ étapes 2 à 8 : les tours
def _tours(etape: int) -> list[dict]:
    return [t for t in boucle.lire_journal() if t["etape"] == etape]


def _juge(t: dict) -> bool:
    """Tour fermé où le juge a rendu une décision sur un candidat."""
    return bool(t.get("verdict")) and t["verdict"] not in ("PANNE", boucle.DEPART) and t.get("decision_du_juge") in ("candidat", "champion", "indeterminee")


def _hors_de_portee(t: dict) -> bool:
    return bool((t.get("mesures_du_juge") or {}).get("hors_de_portee"))


def _familles(tours: list[dict]) -> list[str]:
    """Familles vraiment différentes (outils/boucle.py, `meme_nom`)."""
    vues: list[str] = []
    for t in tours:
        if not any(boucle.meme_nom(t["famille"], f) for f in vues):
            vues.append(t["famille"])
    return vues


def _alternatives(n: int):
    juges = [t for t in _tours(n) if _juge(t)]
    f = _familles(juges)
    return len(juges) >= MIN_TOURS and len(f) >= MIN_FAMILLES, (f"{len(juges)} tours jugés, {len(f)} familles ({', '.join(f) or 'aucune'}) ; "
                                                                f"exigé : {MIN_TOURS} tours, {MIN_FAMILLES} familles")


def _ligne_plateau(n: int) -> dict:
    """Un tour ouvert ou un progrès caché n'est pas un plateau manqué : c'est une étape pas finie, jamais négociable."""
    etat = {"negociable": True}

    def plateau():
        tours = _tours(n)
        couronnes = [i for i, t in enumerate(tours) if t.get("verdict") in ("AMÉLIORÉ", boucle.DEPART)]
        depuis = tours[couronnes[-1] + 1:] if couronnes else tours
        ouverts = [t["id"] for t in tours if not t.get("verdict")]
        caches = [t["id"] for t in tours if t.get("progres_refuse_par_le_chercheur")]     # la boucle lève la marque si ce progrès est couronné depuis
        etat["negociable"] = not ouverts and not caches
        derniers = [t for t in depuis if _juge(t) and not _hors_de_portee(t)][-PLATEAU_TOURS:]
        f = _familles(derniers)
        ok = len(derniers) == PLATEAU_TOURS and len(f) >= PLATEAU_FAMILLES and not ouverts and not caches
        return ok, (f"{len(derniers)} derniers tours jugés sans progrès ({[t['id'] for t in derniers]}) dans {len(f)} familles ; exigé : {PLATEAU_TOURS} tours, "
                    f"{PLATEAU_FAMILLES} familles ; tours encore ouverts : {ouverts or 'aucun'} ; progrès refusés par le chercheur : {caches or 'aucun'}")

    x = _juger("2. Plateau", plateau)
    return {**x, "negociable": etat["negociable"]}


def _proposition_traitee(p: dict, par_id: dict, quand: str) -> bool:
    t = par_id.get(p.get("tour"))
    teste = bool(t) and bool(t.get("verdict")) and t["verdict"] != "PANNE" and t.get("debut", "") >= quand
    return teste or _texte(p.get("ecartee"), 20)


def _defi(n: int, d: Path, racine: Path):
    j = _dict(d / "defi.json")
    _exiger(j, "defi.json absent ou illisible")
    quand = j.get("quand")
    _exiger(isinstance(quand, str) and INSTANT.fullmatch(quand) and quand <= boucle._maintenant(), f"date du défi illisible ou future : {quand}")
    dernier = max((t.get("fin") or "" for t in _couronnes(n)), default="")
    _exiger(quand >= dernier, f"défi du {quand}, plus ancien que le dernier couronnement ({dernier})")
    _exiger(_existe(j.get("rapport"), racine), "rapport du sous-agent du défi absent ou vide")
    props, errs = _liste(j.get("propositions")), _liste(j.get("erreurs"))
    _exiger(len(props) == len(j.get("propositions") or []) and len(errs) == len(j.get("erreurs") or []), "propositions ou erreurs mal formées")
    _exiger(props or errs, "défi vide : ni proposition, ni erreur")
    par_id = {t["id"]: t for t in _tours(n)}
    manques = [str(p.get("id")) for p in props if not _proposition_traitee(p, par_id, quand)]
    manques += [f"erreur {e.get('id')}" for e in errs if e.get("statut") not in ("corrigee", "infondee")
                or not (_existe(e.get("preuve"), racine) or _texte(e.get("preuve"), RAISON_MIN))]
    return not manques, f"défi du {quand} ; {len(props)} propositions, {len(errs)} erreurs signalées ; non traitées : {manques or 'aucune'}"


# ------------------------------------------------------------------ étapes 2 à 8 : le champion
def _periodes(periode) -> list[list[str]]:
    """Une période (ou une liste de périodes) sous une seule forme."""
    p = periode if isinstance(periode, (list, tuple)) else []
    p = [p] if len(p) == 2 and all(isinstance(x, str) for x in p) else p
    p = [list(x) for x in p if isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(v, str) for v in x)]
    _exiger(p, f"période illisible : {periode!r}"[:200])
    return p


def _proche(a, b) -> bool:
    return _nombre(a) and _nombre(b) and abs(a - b) <= 1e-9 * max(1.0, abs(b))


def _fichier_periode(n: int) -> tuple[dict, dict]:
    """(champion d'etat.json, son tour au journal) : le dernier tour couronné de l'étape, relié au précédent."""
    c = boucle.lire_etat()["champions"].get(str(n))
    couronnes = _couronnes(n)
    _exiger(couronnes, "aucun tour couronné au journal des boucles : un champion posé à la main ne compte pas")
    _exiger(c, "aucun champion dans etat.json")
    t = couronnes[-1]
    faux = [a for a, b in CHAMPS_DU_CHAMPION.items() if c.get(a) != t.get(b)]
    _exiger(not faux, f"le champion d'etat.json n'est pas celui du dernier tour couronné ({t['id']}) : {', '.join(faux)}")
    avant = _couronnes_avant(n)
    for x in couronnes:
        if x["verdict"] == boucle.DEPART:
            _exiger(n == boucle.PREMIERE_ETAPE_NOTEE or (avant and avant["empreinte_table"] == x.get("empreinte_table")),
                    f"tour {x['id']} : le point de départ n'est pas le champion de l'étape précédente")
        else:
            battu = x.get("champion_battu") or {}
            _exiger(avant and battu.get("sha256") == avant["sha256_candidat"] and battu.get("tour") == avant["id"] and x.get("decision_du_juge") == "candidat",
                    f"tour {x['id']} : couronné sans battre le champion précédent")
        avant = x
    return c, t


def _couronnes_avant(n: int) -> dict | None:
    """Dernier tour couronné des étapes d'avant (le champion à battre en arrivant)."""
    for k in range(n - 1, boucle.PREMIERE_ETAPE_NOTEE - 1, -1):
        if _couronnes(k):
            return _couronnes(k)[-1]
    return None


def _noter(chemin: Path, periode, symbole: str) -> dict:
    """Le juge du score, avec le levier que le compte donne sur cet indice (décision D065)."""
    from outils import score
    return score.calculer(score.lire_table(chemin), boucle._vers_periode(periode), detail=True, levier_max=score.levier_du_compte(symbole))


def _champion_recalcule(n: int, m: dict, racine: Path) -> tuple[dict, str]:
    """Champion lié au journal, score refait. Rend (mesures du juge, détail) ; Refus sinon."""
    c, t = _fichier_periode(n)
    _exiger(_periodes(m.get("periode")) == _periodes(t.get("periode")), f"la période de la fiche {m.get('periode')} n'est pas celle jugée par la boucle {t.get('periode')}")
    _exiger(m.get("sha256_champion") == t["sha256_candidat"], "la liste de la fiche n'est pas celle du dernier tour couronné")
    sc = _noter(racine / boucle._fichier_couronne(c), t["periode"], m.get("symbole"))
    _exiger(sc.get("verdict") == "OK", f"score du champion : {sc.get('verdict')} {sc.get('raisons') or ''}")
    _exiger(_proche(sc.get("score"), t.get("score_mesure")), f"score recalculé {sc.get('score')}, mesuré au couronnement {t.get('score_mesure')}")
    return sc, f"tour {t['id']} ({t['verdict']}) ; score recalculé {sc['score']} (mesuré {t['score_mesure']}, officiel {t.get('score_apres')})"


def _comparaison_refaite(n: int):
    """La comparaison du dernier tour couronné, refaite avec les copies gardées par la boucle."""
    from outils import comparer, score
    _, t = _fichier_periode(n)
    if t["verdict"] == boucle.DEPART:
        return f"tour {t['id']} : point de départ, rien n'a été battu"
    battu = t.get("champion_battu") or {}
    rapport = _dict(boucle.RACINE / str(t.get("comparaison")))
    entrees = rapport.get("entrees") if isinstance(rapport.get("entrees"), dict) else {}
    _exiger(entrees.get("sha256_candidat") == t["sha256_candidat"] and entrees.get("sha256_champion") == battu.get("sha256"),
            f"rapport de comparaison du tour {t['id']} absent, ou fait sur d'autres listes")

    def lire(sha, copie=None):
        copie = copie or next(iter(sorted((boucle.DOSSIER / "champions").glob(f"{sha}.*"))), None)
        f = boucle.RACINE / str(copie)
        _exiger(isinstance(sha, str) and _sha(f) == sha, f"copie de la liste {str(sha)[:12]} absente ou changée")
        return score.lire_table(f)

    ref = entrees.get("sha256_reference")
    r = comparer.comparer(lire(t["sha256_candidat"], t.get("copie_table")), lire(battu.get("sha256"), battu.get("copie_table")), boucle._vers_periode(t["periode"]), n,
                          tr_reference=lire(ref) if ref else None, score_officiel=t.get("score_avant"))
    _exiger(r.get("decision") == "candidat", f"comparaison du tour {t['id']} refaite : {r.get('decision')} ({r.get('raison')})")
    _exiger(bool(r.get("par_departage")) == bool(t.get("par_departage")) and _proche(r.get("score_officiel"), t.get("score_apres")),
            f"comparaison du tour {t['id']} refaite : départage ou score officiel différents du journal")
    return f"tour {t['id']} : le champion bat encore la liste du tour {battu.get('tour')}"


# ------------------------------------------------------------------ étapes 2 à 8 : la fiche du champion
def _defauts_de_la_fiche(m: dict, n: int, racine: Path) -> list[str]:
    """Tout ce qui manque à champion.json (voir l'en-tête)."""
    from labo import couts, marche
    d = [] if m.get("etape") == n else [f"etape : {m.get('etape')!r} au lieu de {n}"]
    d += [] if m.get("symbole") in couts.config()["symboles"] else [f"symbole inconnu : {m.get('symbole')!r}"]
    if not isinstance(m.get("generateur"), str) or not re.fullmatch(r"[A-Za-z_][\w.]*:[A-Za-z_]\w*", m["generateur"]):
        d.append("generateur : « module:fonction » attendu")
    if m.get("scenario") != "base" or m.get("latence_ms") != int(marche.config()["latence_reference_ms"]):
        d.append("scenario ou latence_ms : ce ne sont pas les réglages de référence du moteur")
    if isinstance(m.get("max_positions"), bool) or not isinstance(m.get("max_positions"), int) or m["max_positions"] < 1:
        d.append("max_positions : un entier d'au moins 1 est attendu")
    for cle in ("champion", "decisions", "config_champion", "controle", "decisions_controle"):
        d += [] if _existe(m.get(cle), racine) else [f"{cle} : fichier absent ou vide ({m.get(cle)!r})"]
    for cle in ("champion", "decisions"):
        d += [] if _existe(m.get(cle), racine) and _sha(racine / m[cle]) == m.get(f"sha256_{cle}") else [f"sha256_{cle} : pas l'empreinte du fichier"]
    if _liste(m.get("voisins")) != (m.get("voisins") or []) or not all(_existe(v.get("table"), racine) for v in _liste(m.get("voisins"))):
        d.append("voisins : une liste de {parametre, valeur, table} aux fichiers présents est attendue")
    elif any(_sha(racine / v["table"]) == m.get("sha256_champion") for v in _liste(m.get("voisins"))):
        d.append("voisins : une liste de voisin est celle du champion")
    refaits = {x.get("enregistre") for x in _liste(m.get("relances")) if _texte(x.get("commande")) and "{sortie}" in x["commande"]}
    voulus = [m.get("champion"), m.get("controle"), *(v.get("table") for v in _liste(m.get("voisins")))]
    oublies = [str(x) for x in voulus if x not in refaits]
    return d + ([f"relances : pas de commande pour refaire {', '.join(oublies[:4])}"] if oublies else [])


def _fiche(n: int, racine: Path) -> dict:
    m = _dict(racine / "rapports" / f"etape{n}" / "champion.json")
    _exiger(m, "champion.json absent ou illisible")
    defauts = _defauts_de_la_fiche(m, n, racine)
    _exiger(not defauts, "fiche incomplète : " + " ; ".join(defauts))
    _exiger(_dans_l_histoire(m.get("commit"), racine), f"commit inconnu de cette branche : {m.get('commit')}")
    for rel in (m["generateur"].split(":")[0].replace(".", "/") + ".py", m["config_champion"]):
        code, octets = _git(racine, "show", f"{m['commit']}:./{rel}")
        _exiger(code == 0 and _fichier(rel, racine) and octets == (racine / rel).read_bytes(), f"{rel} n'est pas tel qu'au commit {m['commit'][:8]}")
    return m


# ------------------------------------------------------------------ étapes 2 à 8 : les juges relancés
RELANCES = {"temoin.json": ("outils/temoin.py", "bat_le_hasard"), "causalite.json": ("outils/causalite.py", "causal"),
            "rejeu_ticks.json": ("outils/rejouer_ticks.py", "tient_au_tick"), "stabilite.json": ("outils/stabilite.py", "stable"),
            "reproductibilite.json": ("outils/reproduire.py", "identique")}


def _contredit(nom: str, d: Path, relance: dict, m: dict, racine: Path) -> str | None:
    """Ce que le rapport `nom` posé sur le disque dit de contraire à la relance. Absent : rien (il ne sert qu'au lecteur)."""
    if not (d / nom).exists():
        return None
    j, (juge, cle) = _dict(d / nom), RELANCES[nom]
    attendu = {"juge": juge, cle: relance.get(cle), "sha256_champion": m["sha256_champion"], "empreinte_juges": empreintes.empreinte_globale(racine)}
    faux = [k for k, v in attendu.items() if j.get(k) != v]
    return f"le rapport {nom} contredit la relance ({', '.join(faux)})" if faux else None


def _verdict_de(nom: str, d: Path, relance: dict, m: dict, racine: Path, detail: str) -> str:
    _exiger(relance.get(RELANCES[nom][1]) is True, f"relance : {detail} ; {relance.get('raison') or relance.get('raisons') or ''}")
    contraire = _contredit(nom, d, relance, m, racine)
    _exiger(not contraire, str(contraire))
    return f"relancé par la porte : {detail}"


def _memes(r: dict, m: dict, champs: dict, juge: str) -> None:
    """Le juge a-t-il bien jugé le champion de la fiche ? `champs` : {champ du rapport : valeur attendue}."""
    faux = [f"{k} {r.get(k)!r} au lieu de {v!r}"[:160] for k, v in champs.items() if (_periodes(r.get(k)) if k == "periode" else r.get(k)) != v]
    _exiger(not faux, f"{juge} : " + " ; ".join(faux))


def _attendu(m: dict) -> dict:
    return {"symbole": m["symbole"], "periode": _periodes(m["periode"]), "scenario": m["scenario"], "sha256_champion": m["sha256_champion"],
            "sha256_decisions": m["sha256_decisions"]}


def _relancer_temoin(n: int, m: dict, d: Path, racine: Path):
    from outils import essais, temoin
    variantes = max(1, essais.nombre_variantes(n))
    r = temoin.juger_fichiers(m["symbole"], m["periode"], racine / m["decisions"], racine / m["champion"], scenario=m["scenario"], n_variantes=variantes)
    detail = f"valeur p = {r.get('p_valeur')} pour {variantes} variantes comptées dans l'étape"
    texte = _verdict_de("temoin.json", d, r, m, racine, detail)
    _memes(r, m, _attendu(m) | {"tirages_du_juge": True, "memes_ordres_que_le_champion": True}, "témoin")
    lu = _dict(d / "temoin.json").get("n_variantes")
    _exiger(lu is None or (_nombre(lu) and lu >= variantes), f"temoin.json corrigé de {lu} variantes, le compteur en dit {variantes}")
    return texte


def _relancer_causalite(m: dict, d: Path, racine: Path):
    from outils import causalite
    r = causalite.juger_fichiers(m["generateur"], m["symbole"], m["periode"], racine / m["decisions"], racine / m["champion"], n_coupes=N_COUPES_MIN, scenario=m["scenario"])
    texte = _verdict_de("causalite.json", d, r, m, racine, f"{r.get('n_coupes')} coupes, {r.get('n_ecarts')} écart(s)")
    _memes(r, m, _attendu(m) | {"memes_decisions_que_le_champion": True}, "causalité")
    _exiger(r["n_coupes"] >= N_COUPES_MIN, f"{r['n_coupes']} coupes (minimum {N_COUPES_MIN})")
    return texte


def _relancer_rejeu(m: dict, d: Path, racine: Path):
    from outils import interdits, rejouer_ticks, score
    r, _ = rejouer_ticks.juger_fichiers(m["symbole"], m["periode"], racine / m["decisions"], racine / m["champion"], max_positions=m["max_positions"],
                                        scenario=m["scenario"], latence_ms=m["latence_ms"])
    texte = _verdict_de("rejeu_ticks.json", d, r, m, racine, f"score au tick {r.get('score_au_tick')} pb/j contre {r.get('score_rapide')} avec le moteur rapide")
    _memes(r, m, _attendu(m) | {"latence_ms": m["latence_ms"], "max_positions": m["max_positions"], "reglages_de_reference": True, "memes_ordres_que_le_champion": True,
                                "decisions_non_admises": 0, "limites_trop_tardives": 0}, "rejeu au tick")
    _exiger(not r.get("mois_ticks_manquants") and not r.get("mois_sans_ticks"), "ticks manquants")
    _exiger(r.get("positions_simultanees_observees", 99) <= m["max_positions"], "plus de positions ouvertes ensemble que la fiche n'en permet")
    marques = int(interdits.ordres_marques(score.lire_table(racine / m["champion"])).sum())
    vus = ((r.get("silences_imprevus_traverses") or {}).get("moteur_rapide") or {}).get("ordres")
    _exiger(marques == vus, f"{marques} ordres marqués « silence » dans la liste, {vus} au rejeu")
    ecrit = _dict(d / "rejeu_ticks.json")
    faux = [k for k in ("symbole", "scenario", "latence_ms", "max_positions", "sha256_decisions") if ecrit and ecrit.get(k) != r.get(k)]
    faux += ["periode"] if ecrit and _periodes(ecrit.get("periode")) != _periodes(r["periode"]) else []
    _exiger(not faux, f"le rapport rejeu_ticks.json a été fait avec d'autres réglages ({', '.join(faux)})")
    return texte + f" ; {marques} ordres pris dans un arrêt de la source"


def _relancer_stabilite(n: int, m: dict, d: Path, racine: Path):
    from outils import stabilite
    r = stabilite.juger(m, n, noter_regard=False, racine=racine)
    if not (r.get("controle") or {}).get("regard_inscrit"):          # premier passage : le regard est inscrit une seule fois
        r = stabilite.juger(m, n, noter_regard=True, racine=racine)
    parties = {k: r[k] for k in ("periodes", "controle", "voisins")}
    raisons = [f"{k} : {x.get('raison') or 'refusé'}" for k, x in parties.items() if not x.get("ok")]
    texte = _verdict_de("stabilite.json", d, r, m, racine, ", ".join(f"{k} {x.get('ok')}" for k, x in parties.items()) + (" ; " + " ; ".join(raisons) if raisons else ""))
    _memes(r, m, {"sha256_champion": m["sha256_champion"], "periode": _periodes(m["periode"])}, "stabilité")
    c = r["controle"]
    _exiger(c.get("regard_inscrit") is True and c.get("memes_ordres_que_ses_decisions") is True, "liste de contrôle non liée à ses décisions")
    return texte + f" ; regard n° {c.get('rang_du_regard')} sur la zone de contrôle"


def _relancer_causalite_controle(n: int, m: dict, racine: Path):
    """La liste de la zone de contrôle vient-elle bien du bot ? Le même générateur doit y redonner ses décisions."""
    from outils import causalite, scelle, stabilite
    motif = stabilite._motif(m["sha256_champion"], _sha(racine / m["controle"]))
    inscrits = [x for x in scelle.lire_registre().get("regards_controle") or [] if x.get("motif") == motif]
    _exiger(inscrits, "aucun regard inscrit pour cette liste de contrôle : la stabilité n'a pas pu la juger")
    r = causalite.juger_fichiers(m["generateur"], m["symbole"], stabilite._zone("controle"), racine / m["decisions_controle"], racine / m["controle"],
                                 n_coupes=N_COUPES_MIN, scenario=m["scenario"], regard_controle=(n, motif))
    _exiger(r.get("causal") is True and r.get("memes_decisions_que_le_champion") is True, f"zone de contrôle : {r.get('raison') or r.get('ecarts')}")
    return f"relancé par la porte sur la zone de contrôle : {r.get('n_coupes')} coupes, mêmes décisions que le bot"


def _relancer_reproduction(n: int, m: dict, d: Path, racine: Path):
    from outils import reproduire
    _exiger(not reproduire.coffres(racine), "une relance précédente n'a pas tout remis en place : python outils/reproduire.py --remettre")
    try:
        r = reproduire.reproduire(n, racine=racine)
    finally:
        reproduire.remettre(racine)
    texte = _verdict_de("reproductibilite.json", d, r, m, racine, f"{len(r.get('fichiers') or [])} fichier(s) refaits, {r.get('n_ecarts', '?')} écart(s)")
    refaits = {x.get("enregistre") for x in r["fichiers"]}
    _exiger(refaits >= {x["enregistre"] for x in m["relances"]} and r.get("sha256_champion") == m["sha256_champion"], "tous les fichiers de la fiche n'ont pas été refaits")
    ecrits = _liste(_dict(d / "reproductibilite.json").get("fichiers"))
    changes = [x.get("enregistre") for x in ecrits if _sha(racine / str(x.get("enregistre"))) != x.get("sha256")]
    _exiger(not changes, f"changés depuis reproductibilite.json : {changes}")
    return texte


# ------------------------------------------------------------------ étapes 2 à 8 : le nombre d'essais
def _correction_des_essais(n: int, sc: dict):
    """Le champion résiste-t-il au nombre de variantes essayées dans l'étape ? Le nombre vient du compteur, jamais d'une pièce."""
    from outils import essais, stats
    variantes, c = essais.nombre_variantes(n), boucle.compte_essais()
    _exiger(variantes >= 1, "aucune variante inscrite au compteur pour cette étape")
    r = stats.sharpe_deflate(sc["_croissances"], variantes, c.get("variance_sharpes"), c.get("jours_des_essais"))
    return _nombre(r["dsr"]) and r["dsr"] >= SEUIL_DSR, (f"Sharpe dégonflé : probabilité {r['dsr']} (minimum {SEUIL_DSR}) pour {variantes} variantes comptées dans l'étape "
                                                         f"{r.get('raison', '')}").strip()


def _essais_annonces(d: Path) -> dict[str, int]:
    """Essais annoncés par les rapports de l'étape (champ `essais` ou `n_reglages_essayes`) ; un même contenu ne compte qu'une fois."""
    vus, annonces = set(), {}
    for f in sorted(d.rglob("*.json")) if d.is_dir() else []:
        j, sha = _dict(f), _sha(f)
        x = next((j[k] for k in ("essais", "n_reglages_essayes") if _nombre(j.get(k)) and j[k] > 0), 0)
        if x and sha not in vus:
            annonces[f.relative_to(d).as_posix()] = int(math.ceil(x))
        vus.add(sha)
    return annonces


def _essais_inscrits(n: int, d: Path):
    from outils import essais
    sans = [t["id"] for t in _tours(n) if t.get("verdict") and essais.compte(n, tour=t["id"])["n_essais"] < 1]
    annonces, compte = _essais_annonces(d), essais.compte(n)["n_essais"]
    total = sum(annonces.values())
    return not sans and total <= compte, (f"{compte} essais au compteur pour l'étape {n}, {total} annoncés par {len(annonces)} rapports ; "
                                          f"tours fermés sans aucun essai inscrit : {sans or 'aucun'}")


# ------------------------------------------------------------------ étapes 2 à 8 : les pièces propres
def _positifs(lignes: list[dict], *cles) -> bool:
    return bool(lignes) and all(_nombre(x.get(k)) and x[k] >= 0 for x in lignes for k in cles)


def _calibration(j: dict, _n_ordres: int) -> str:
    t = _liste(j.get("tranches"))
    _exiger(len(t) >= 5 and _positifs(t, "probabilite_annoncee", "part_gagnante", "n"), "« tranches » : au moins 5 {probabilite_annoncee, part_gagnante, n}")
    _exiger(all(x["probabilite_annoncee"] <= 1 and x["part_gagnante"] <= 1 for x in t) and sum(x["n"] for x in t) > 0, "tranches : probabilités au-dessus de 1, ou vides")
    ecart = sum(x["n"] * abs(x["probabilite_annoncee"] - x["part_gagnante"]) for x in t) / sum(x["n"] for x in t)
    return f"{len(t)} tranches, écart moyen entre l'annonce et la réalité : {100 * ecart:.1f} points"


def _surface(j: dict, _n_ordres: int) -> str:
    p = _liste(j.get("points"))
    _exiger(_positifs(p, "objectif", "stop", "duree_s") and all(_nombre(x.get("score")) for x in p), "« points » : une liste de {objectif, stop, duree_s, score}")
    tailles = [len({x[k] for x in p}) for k in ("objectif", "stop", "duree_s")]
    _exiger(min(tailles) >= 2, f"ce n'est pas une surface : {tailles} valeurs d'objectif, de stop et de durée (au moins 2 de chaque)")
    return f"{len(p)} points : {tailles[0]} objectifs, {tailles[1]} stops, {tailles[2]} durées"


def _entonnoir(j: dict, n_ordres: int) -> str:
    f = _liste(j.get("filtres"))
    _exiger(_positifs(f, "supprimees") and all(_texte(x.get("nom")) and _nombre(x.get("gain_supprime_pb")) for x in f), "« filtres » : une liste de {nom, supprimees, gain_supprime_pb}")
    _exiger(_nombre(j.get("vues")) and j["vues"] - sum(x["supprimees"] for x in f) == j.get("prises"), "occasions vues − supprimées ≠ prises")
    _exiger(j["prises"] == n_ordres, f"{j['prises']} occasions prises, la liste du champion a {n_ordres} ordres")
    return f"{j['vues']} occasions vues, {len(f)} filtres, {j['prises']} prises"


def _risque(j: dict, _n_ordres: int) -> str:
    c = _liste(j.get("courbe"))
    _exiger(len(c) >= 5 and _positifs(c, "risque", "perte_max", "probabilite_de_ruine") and all(_nombre(x.get("gain")) for x in c),
            "« courbe » : au moins 5 {risque, gain, perte_max, probabilite_de_ruine}")
    _exiger(j.get("choix") in [x["risque"] for x in c], "« choix » : un des risques de la courbe")
    return f"{len(c)} niveaux de risque, choix {j['choix']}"


def _reentrainement(j: dict, _n_ordres: int) -> str:
    f = _liste(j.get("frequences"))
    _exiger(len(f) >= 2 and _positifs(f, "jours") and all(_nombre(x.get("score")) for x in f), "« frequences » : au moins 2 {jours, score}")
    _exiger(j.get("choix") in [x["jours"] for x in f], "« choix » : une des fréquences mesurées")
    return f"{len(f)} fréquences mesurées, choix {j['choix']} jours"


def _reserve(j: dict, _n_ordres: int) -> str:
    _exiger(isinstance(j.get("familles"), list) and j["familles"] and _nombre(j.get("occasions_par_jour")) and j["occasions_par_jour"] > 0, "« familles » et « occasions_par_jour »")
    return f"{len(j['familles'])} familles de signaux, {j['occasions_par_jour']} occasions par jour"


# étape : [(nom de la ligne, fichier, contrôle du contenu)] ; le contrôle dit ce qu'il attend quand il refuse
PIECES = {3: [("réserve d'occasions mesurée", "reserve.json", _reserve)],
          4: [("probabilités de l'IA vérifiées (calibration)", "calibration.json", _calibration)],
          5: [("surface objectif × stop × durée", "surface.json", _surface)],
          6: [("entonnoir des occasions et coût de chaque filtre", "entonnoir.json", _entonnoir)],
          7: [("courbe risque, gain, perte maximale, probabilité de ruine", "risque.json", _risque)],
          8: [("fréquence de réentraînement mesurée", "reentrainement.json", _reentrainement)]}


def _piece(n: int, nom: str, controle, m: dict, racine: Path):
    """Une pièce chiffrée : contenu attendu, juges actuels, champion actuel, et refaite par la reproductibilité."""
    from outils import score
    rel = f"rapports/etape{n}/{nom}"
    j = _dict(racine / rel)
    _exiger(j, f"{nom} absent, vide ou illisible")
    _exiger(j.get("empreinte_juges") == empreintes.empreinte_globale(racine) and j.get("sha256_champion") == m["sha256_champion"],
            f"{nom} : fait avec d'autres juges ou pour un autre champion")
    refaite = rel in {x.get("enregistre") for x in m["relances"]}
    _exiger(refaite or _texte(j.get("non_relancee"), RAISON_MIN), f"{nom} : ni refaite par « relances », ni raison écrite (non_relancee)")
    return controle(j, len(score.lire_table(racine / m["champion"]))) + (" ; refaite à la relance" if refaite else f" ; pas refaite : {j['non_relancee']}")


def _classement(d: Path, m: dict, racine: Path):
    """Étape 2 : les 14 indices, « sans données » seulement si l'étape 1 l'a constaté, et les deux premiers scores refaits."""
    from labo import horaires
    j = _dict(d / "classement.json")
    _exiger(j.get("empreinte_juges") == empreintes.empreinte_globale(racine) and j.get("complet") is True, "classement.json absent, incomplet, ou fait avec d'autres juges")
    rangs = {x.get("indice"): x for x in _liste(j.get("classement"))}
    constates = set(_dict(racine / "rapports" / "etape1" / "qualite_donnees.json").get("indices_sans_donnees") or {})
    absents = [i for i in INDICES_FUSION if i not in rangs and i not in constates]
    _exiger(not absents, f"indices ni classés, ni constatés sans données par l'étape 1 : {absents}")
    premier, second = j.get("premier"), j.get("challenger")
    _exiger(premier in rangs and second in rangs and premier != second, f"premier {premier!r} et challenger {second!r} doivent être deux indices classés")
    _exiger(horaires.nom_fusion(m["symbole"]) == premier, f"le champion joue {m['symbole']}, le premier du classement est {premier}")
    for i in (premier, second):
        x = rangs[i]
        p = "long" if x.get("score_long") is not None else "court"
        rel, periode = x.get(f"table_{p}"), (j.get("periodes") or {}).get(p)
        _exiger(_existe(rel, racine) and _sha(racine / rel) == x.get(f"sha256_table_{p}"), f"{i} : liste d'ordres du classement absente ou changée")
        sc = _noter(racine / rel, periode, i)
        _exiger(sc.get("verdict") == "OK" and _proche(sc.get("score"), x.get(f"score_{p}")), f"{i} : score refait {sc.get('score')} ({sc.get('verdict')}), annoncé {x.get(f'score_{p}')}")
    return f"{len(rangs)} indices classés, sans données : {sorted(constates)} ; premier {premier}, challenger {second}, scores refaits"


def _tour_cite(j: dict, n: int) -> dict:
    """Le tour jugé que cite une pièce : une comparaison ne vaut que par le journal des boucles."""
    t = next((t for t in _tours(n) if t["id"] == j.get("tour") and _juge(t)), None)
    _exiger(t, f"« tour » : {j.get('tour')!r} n'est pas un tour jugé de l'étape {n}")
    return t


def _ia_contre_sans_ia(d: Path, m: dict):
    """Étape 4 : un tour où la liste avec IA, couronnée, a battu au-delà du bruit le bot sans IA (le champion d'arrivée)."""
    t = _tour_cite(_dict(d / "ia_contre_sans_ia.json"), 4)
    sans_ia = _couronnes_avant(4)
    _exiger(sans_ia and (t.get("champion_battu") or {}).get("sha256") == sans_ia["sha256_candidat"], f"tour {t['id']} : la liste battue n'est pas le bot sans IA de l'étape 3")
    _exiger(t["verdict"] == "AMÉLIORÉ" and t.get("decision_du_juge") == "candidat" and not t.get("par_departage")
            and (t.get("mesures_du_juge") or {}).get("au_dela_du_bruit") is True, f"tour {t['id']} : l'IA ne bat pas nettement le bot sans IA")
    _exiger(_periodes(t.get("periode")) == _periodes(m["periode"]), "comparaison faite sur une autre période que celle du champion")
    return f"tour {t['id']} : écart {t['mesures_du_juge'].get('ecart_croissance_pb')} pb/j, au-delà du bruit"


def _challenger(d: Path, m: dict, racine: Path):
    """Étape 8 : le challenger de l'étape 2, présenté à un tour de l'étape, a perdu contre un champion de l'étape."""
    from labo import horaires
    j = _dict(d / "challenger.json")
    t = _tour_cite(j, 8)
    attendu = _dict(racine / "rapports" / "etape2" / "classement.json").get("challenger")
    _exiger(_texte(j.get("symbole")) and horaires.nom_fusion(j["symbole"]) == attendu, f"« symbole » : {j.get('symbole')!r}, le challenger de l'étape 2 est {attendu}")
    _exiger(t.get("decision_du_juge") == "champion", f"tour {t['id']} : décision {t.get('decision_du_juge')!r} (le champion doit l'emporter)")
    _exiger(_periodes(t.get("periode")) == _periodes(m["periode"]), "comparaison faite sur une autre période que celle du champion")
    return f"{j['symbole']} rejugé au tour {t['id']} : le champion l'emporte"


def _erreurs_etudiees(m: dict, racine: Path):
    f = _fichier("rapports/etape4/erreurs.md", racine)
    _exiger(f, "erreurs.md absent ou vide")
    texte = f.read_text(encoding="utf-8")
    _exiger(m["sha256_champion"][:12] in texte and "journ" in texte.lower() and "trade" in texte.lower(),
            "erreurs.md doit porter les 12 premiers caractères de l'empreinte du champion et parler des trades et des journées perdants")
    return f"erreurs.md, {len(texte)} caractères"


def _pieces_etape(n: int, d: Path, racine: Path, fiche) -> list[dict]:
    L = [_juger("Pièce : " + nom, lambda f=f, c=c: _piece(n, f, c, fiche(), racine)) for nom, f, c in PIECES.get(n, [])]
    if n == 2:
        L.append(_juger("Pièce : classement de tous les indices", lambda: _classement(d, fiche(), racine)))
    if n == 3:
        L.append(_juger("Pièce : recherche des sources (synthèse lue)", lambda: (_existe("docs/recherche/SYNTHESE.md", racine), "docs/recherche/SYNTHESE.md")))
    if n == 4:
        L.append(_juger("Pièce : l'IA bat nettement le même bot sans IA", lambda: _ia_contre_sans_ia(d, fiche())))
        L.append(_juger("Pièce : étude des trades et des journées perdants", lambda: _erreurs_etudiees(fiche(), racine)))
    if n == 8:
        L.append(_juger("Pièce : journal des tours globaux", lambda: (_existe("docs/TOURS.md", racine), "docs/TOURS.md")))
        L.append(_juger("Pièce : le challenger de l'étape 2 a repassé l'épreuve", lambda: _challenger(d, fiche(), racine)))
    return L


# ------------------------------------------------------------------ étapes 2 à 8 : toutes les lignes
def _une_fois(f):
    """`f` n'est calculée qu'une fois ; un refus est redonné tel quel à chaque appel."""
    garde: dict = {}

    def appel():
        if not garde:
            try:
                garde["valeur"] = f()
            except (Exception, SystemExit) as e:  # noqa: BLE001 — redonné à chaque ligne qui en dépend
                garde["refus"] = e if isinstance(e, Refus) else Refus(f"entrée illisible ou mal formée : {type(e).__name__} : {e}"[:400])
        if "refus" in garde:
            raise garde["refus"]
        return garde["valeur"]
    return appel


def criteres_optimisation(n: int, racine: Path = RACINE, liens: bool = False) -> list[dict]:
    """Les lignes d'une étape 2 à 8. `liens` : sans relancer les juges qui lisent le marché (chaîne des portes, livraison)."""
    d = racine / "rapports" / f"etape{n}"
    fiche = _une_fois(lambda: _fiche(n, racine))
    # en mode « liens », la fiche est seulement lue : ses fichiers et son générateur ont pu bouger depuis
    m = _une_fois(lambda: _dict(d / "champion.json") if liens else fiche())
    champion = _une_fois(lambda: _champion_recalcule(n, m(), racine))
    L = [_juger("0. Porte précédente franchie avec les juges actuels", lambda: _porte_precedente(n, racine), False),
         _juger("1. Alternatives", lambda: _alternatives(n)), _ligne_plateau(n),
         _juger("3. Défi", lambda: _defi(n, d, racine), False),
         _juger("Champion lié à son tour et score refait", lambda: champion()[1], False),
         _juger("Comparaison du tour couronné refaite", lambda: _comparaison_refaite(n), False),
         _juger("6. Juges intacts", lambda: _juges_intacts(racine), False),
         _juger("7. Correction du nombre d'essais", lambda: _correction_des_essais(n, champion()[0])),
         _juger("Essais de l'étape tous inscrits au compteur", lambda: _essais_inscrits(n, d), False)]
    if liens:
        return L

    def lie() -> dict:                                               # rien ne se relance sur un champion que le journal ne connaît pas
        champion()
        return m()

    L += [_juger("Fiche du champion (champion.json)", lambda: f"complète, commit {fiche()['commit'][:8]}", False),
          _juger("Pièce : le champion bat les deux témoins au hasard", lambda: _relancer_temoin(n, lie(), d, racine), False),
          _juger("Pièce : le champion ne lit pas le futur", lambda: _relancer_causalite(lie(), d, racine), False),
          _juger("Pièce : le champion tient quand ses ordres sont rejoués au tick", lambda: _relancer_rejeu(lie(), d, racine), False),
          _juger("4. Stabilité", lambda: _relancer_stabilite(n, lie(), d, racine)),
          _juger("La liste de la zone de contrôle vient du bot", lambda: _relancer_causalite_controle(n, lie(), racine), False),
          _juger("5. Reproductibilité", lambda: _relancer_reproduction(n, lie(), d, racine), False)]
    return L + _pieces_etape(n, d, racine, fiche)


def limite_atteinte(n: int, lignes: list[dict], racine: Path = RACINE) -> dict | None:
    """Renvoie la limite acceptée, ou None."""
    j = _dict(racine / "rapports" / f"etape{n}" / "limite_atteinte.json")
    fausses = [x for x in lignes if not x["ok"]]
    if not j or any(not x["negociable"] for x in fausses):
        return None
    try:
        juges = [t for t in _tours(n) if _juge(t)]
    except ValueError:
        return None
    familles, declarees, preuves = _familles(juges), j.get("lignes"), j.get("preuves")
    rapports = {t.get("rapport") for t in juges}
    ok = len(juges) >= LIMITE_TOURS and len(familles) >= LIMITE_FAMILLES and isinstance(declarees, list) \
        and all(x["ligne"] in declarees for x in fausses) and _texte(j.get("explication"), 80) \
        and isinstance(preuves, list) and bool(preuves) and all(_existe(p, racine) and p in rapports for p in preuves)
    return {"lignes": [x["ligne"] for x in fausses], "explication": j["explication"], "preuves": preuves,
            "tours": len(juges), "familles": len(familles)} if ok else None


# ------------------------------------------------------------------ étape 1 : la vérité des tests
def _fiches_des_indices(racine: Path):
    j = _dict(racine / "labo" / "config" / "indices_fusion.json")
    fiches = j.get("indices", j)
    if isinstance(fiches, list):
        fiches = {str(x.get("symbole_fusion")): x for x in _liste(fiches)}
    manque = [i for i in INDICES_FUSION if not isinstance(fiches.get(i), dict) or any(c not in fiches[i] for c in CHAMPS_INDICE)]
    return not manque, f"indices incomplets ou absents : {manque or 'aucun'}"


def _mois_entre(a: str, b: str) -> list[str]:
    (y0, m0), (y1, m1) = ((int(x) for x in v.split("-")) for v in (a, b))
    return [f"{k // 12}-{k % 12 + 1:02d}" for k in range(12 * y0 + m0 - 1, 12 * y1 + m1)]


def _defauts_du_symbole(sym: str, s: dict, racine: Path, debut_scelle: str) -> list[str]:
    """Les règles d'outils/qualite_donnees.py refaites sur ce que le rapport dit d'un indice ; les mois sont recomptés sur le
    disque (noms de fichiers seulement ; ceux de la zone scellée ne sont pas regardés)."""
    from outils import qualite_donnees as q
    if s.get("erreur"):
        return [f"{sym} : {s['erreur']}"]
    h = s["heure"]
    libres = [m for m in _mois_entre(s["premier_mois"], s["dernier_mois"]) if m < debut_scelle[:7]]
    presents = {f.stem.replace("_", "-") for f in (racine / "donnees" / "s1" / sym).glob("*.npz")}
    d = [] if set(libres) == presents else [f"{len(set(libres) ^ presents)} mois différents entre le rapport et le disque"]
    d += [] if len(libres) >= 1 and s["n_mois"] == len(_mois_entre(s["premier_mois"], s["dernier_mois"])) - len(s["mois_manquants"]) else ["nombre de mois faux"]
    d += ["mois manquants ou vides"] if s["mois_manquants"] or s["mois_vides"] else []
    d += ["heures suspectes"] if len(h["mois_suspects"]) > q.PART_MOIS_SUSPECTS_MAX * h["mois_mesures"] else []
    d += [] if h["mois_mesures"] >= 0.8 * len(libres) else ["test d'heure mesurable sur trop peu de mois"]
    d += [] if 0 < s["ticks_gardes"] <= s["ticks_bruts"] and s["hors_ordre"] <= 1e-6 * s["ticks_bruts"] else ["ticks absents ou hors ordre"]
    trous = s["minutes_de_trous_inattendus"] / s["minutes_attendues"]
    d += [] if trous <= q.PART_TROUS_MAX and abs(trous - s["part_de_trous_inattendus"]) < 1e-4 else ["trop de trous, ou part des trous fausse"]
    return [f"{sym} : {x}" for x in d]


def _qualite(d: Path, racine: Path):
    """Le verdict de qualite_donnees.json est refait à partir de ses chiffres : un mot « OK » ne suffit pas."""
    from labo import couts
    from outils import scelle
    q, conf = _dict(d / "qualite_donnees.json"), couts.config()["symboles"]
    syms = q.get("symboles")
    _exiger(isinstance(syms, dict) and syms, "qualite_donnees.json absent ou sans indices")
    defauts = [f"{x} : pas contrôlé" for x in conf if x not in syms]
    for sym, s in syms.items():
        try:
            defauts += _defauts_du_symbole(sym, s, racine, str(scelle.date_debut("scelle")))
        except (KeyError, TypeError, ValueError, ZeroDivisionError, AttributeError) as e:
            defauts.append(f"{sym} : contrôle incomplet ({type(e).__name__} : {e})")
    sans = q.get("indices_sans_donnees") or {}
    attendus = sorted(set(INDICES_FUSION) - {conf[x].get("fusion") for x in syms if x in conf})
    defauts += [] if sorted(sans) == attendus and all(_texte(x, 20) for x in sans.values()) else [f"indices sans données : {sorted(sans)}, attendus avec leur raison : {attendus}"]
    defauts += [] if q.get("verdict") == "OK" and not q.get("problemes") else [f"verdict {q.get('verdict')}"]
    return not defauts, f"{len(syms)} indices contrôlés, verdict refait ; sans données : {sorted(sans)} ; défauts : {defauts[:6] or 'aucun'}"


def _calibrage(chemin: Path, racine: Path):
    """Le jugement de chaque mois, de chaque indice et de l'ensemble est refait à partir des mesures gardées."""
    from labo import couts, marche
    from outils import calibrer_moteur as cal
    c, conf = _dict(chemin), couts.config()["symboles"]
    _exiger(c, "calibrage_moteur.json absent ou illisible")
    _exiger(c.get("_version") == cal.VERSION, f"rapport au format {c.get('_version')}, format actuel {cal.VERSION} : à refaire")
    _exiger(c.get("_empreinte_moteur") == empreintes.empreinte_groupe("moteur", racine), "calibrage fait avec un autre moteur : à refaire")
    tol, defauts = float(marche.config()["tolerance_en_spreads"]), [f"{x} absent" for x in conf if not isinstance(c.get(x), dict)]
    for sym in (x for x in conf if isinstance(c.get(x), dict)):
        lignes = _liste(c[sym].get("verifications"))
        motifs = cal.juger_indice(lignes, cal.ECART_DE_REFERENCE.get(sym, {}))["motifs"] + (["moins de trois mois vérifiés"] if len({x["mois"] for x in lignes}) < 3 else [])
        for x in lignes:
            v = _dict(racine / str(x.get("rapport")))
            memes = v.get("n_ordres") == x["n_ordres"] and (v.get(cal.LATENCE) or {}).get("ecart_par_ordre_envoye_en_spreads") == x["ecart_par_ordre_envoye_en_spreads"]
            motifs += cal.juger_mois(v, tol)["motifs"] if memes else [f"{x['mois']} : rapport du mois absent ou différent"]
        defauts += [f"{sym} : {'; '.join(motifs)}"] if motifs or c[sym].get("ok") is not True else []
    ens = cal.ensemble({k: v for k, v in c.items() if k in conf}, tol)
    defauts += [f"ensemble : {ens['motifs']}"] if not ens["ok"] or (c.get("_ensemble") or {}).get("ok") is not True else []
    return not defauts, f"{len(conf)} indices rejugés, écart général {ens.get('ecart_general_en_spreads')} spread par ordre ; défauts : {defauts[:4] or 'aucun'}"


def programmes_mt5(racine: Path = RACINE) -> dict[str, str | None]:
    """Empreintes des programmes d'outils/mt5/ (écrites par outils/verif_mt5.py dans sa pièce)."""
    return {f: _sha(racine / f) for f in empreintes.JUGES if f.startswith("outils/mt5/")}


def _defauts_du_rejeu(m: dict, racine: Path) -> list[str]:
    """Le rejeu MQL5 : bon moteur, bon programme, bon rapport, et des totaux refaits essai par essai."""
    from outils import verif_mt5 as vm
    r = m.get("rejeu_mql5") if isinstance(m.get("rejeu_mql5"), dict) else {}
    rapport = racine / str(r.get("rapport") or "absent")
    d = [] if r.get("ok") is True and r.get("empreinte_moteur_ticks") == empreintes.empreinte_groupe("moteur_ticks", racine) else ["rejeu refusé, ou fait avec un autre moteur au tick"]
    d += [] if r.get("source_mql5_sha256") == _sha(racine / "outils" / "mt5" / "VerifMoteur.mq5") else ["VerifMoteur.mq5 a changé depuis le rejeu"]
    d += [] if m.get("programmes_mt5") == programmes_mt5(racine) else ["programmes d'outils/mt5/ absents de la pièce, ou changés depuis"]
    if _sha(rapport) is None or _sha(rapport) != r.get("rapport_sha256"):
        return d + ["rapport du rejeu absent ou changé"]
    j = _dict(rapport)
    essais, contre = _liste(j.get("essais")), _liste(j.get("contre_epreuves"))
    n = sum(e["ordres"] for e in essais)
    d += [] if j.get("statut") == "IDENTIQUE" and j.get("essai_complet") is True and not any("erreur" in e for e in essais) else ["le rapport n'est pas un essai complet et identique"]
    d += [] if {e.get("famille") for e in essais} == set(vm.FAMILLES_PAR_DEFAUT.split(",")) and all(e["ordres"] == vm.N_PAR_DEFAUT for e in essais) else ["familles ou nombre d'ordres incomplets"]
    d += [] if n > 0 and n == sum(e["identiques"] for e in essais) == r.get("ordres") == r.get("identiques") else ["totaux faux : tous les ordres doivent être identiques"]
    vues = {x.get("regle_changee") for x in contre if x.get("ordres_differents", 0) > 0}
    return d + ([] if vues == {x[0] for x in vm.REGLES_CHANGEES} else ["contre-épreuves absentes ou pas toutes vues"])


ORDRES_MIN_MT5 = 200     # le même minimum que celui d'un profil jugé par outils/calibrer_moteur.py (`juger_mois`)


def _defauts_du_testeur(m: dict, racine: Path) -> list[str]:
    """« IDENTIQUE » : la comparaison avec le testeur officiel est refaite avec les deux listes d'ordres.

    `testeur_officiel` : {"rapport", "rapport_sha256", "table", "table_sha256", "table_moteur", "table_moteur_sha256", "n_trades",
    "empreinte_juges"}."""
    from outils import score, verdict_final
    t = m.get("testeur_officiel") if isinstance(m.get("testeur_officiel"), dict) else {}
    d = [f"testeur officiel : {k} absent ou changé" for k in ("rapport", "table", "table_moteur") if not _existe(t.get(k), racine) or _sha(racine / t[k]) != t.get(f"{k}_sha256")]
    d += [] if t.get("empreinte_juges") == empreintes.empreinte_globale(racine) else ["testeur officiel : comparaison faite avec d'autres juges"]
    if d:
        return d
    a, b = score.lire_table(racine / t["table"]), score.lire_table(racine / t["table_moteur"])
    c = verdict_final.concordance(a, b)
    d += [] if c["statut"] == "IDENTIQUE" else [f"testeur officiel : comparaison refaite, {c}"]
    return d + ([] if len(a) == t.get("n_trades") and len(a) >= ORDRES_MIN_MT5 else [f"testeur officiel : {len(a)} trades (minimum {ORDRES_MIN_MT5}, annoncés {t.get('n_trades')})"])


def _tentatives_refusees(m: dict, racine: Path) -> int:
    """Modes du testeur officiel dont le journal gardé dit bien « pas de compte »."""
    vus = set()
    for x in _liste(m.get("tentatives")):
        journal = _fichier(x.get("journal"), racine)
        if x.get("refus_sans_compte") is True and journal and REFUS_SANS_COMPTE in _texte_mt5(journal.read_bytes()):
            vus.add(x.get("modele"))
    return len(vus)


def _moteur_contre_mt5(d: Path, racine: Path):
    m = _dict(d / "verif_mt5.json")
    _exiger(m, "verif_mt5.json absent ou illisible")
    statut, defauts = m.get("statut"), _defauts_du_rejeu(m, racine)
    if statut == "IDENTIQUE":
        defauts += _defauts_du_testeur(m, racine)
    elif statut == "NON_VERIFIE_DANS_MT5":
        defauts += [] if _texte(m.get("raison"), RAISON_MIN) and _tentatives_refusees(m, racine) >= 3 else ["raison écrite, ou trois refus « sans compte » prouvés par leur journal, absents"]
    else:
        defauts.append(f"statut {statut}")
    return not defauts, (f"statut : {statut} ; rejeu des règles du moteur en MQL5 : {(m.get('rejeu_mql5') or {}).get('identiques')} ordres identiques ; "
                         f"défauts : {defauts or 'aucun'}"), f"NON VÉRIFIÉ DANS MT5 : {m.get('raison')}" if statut == "NON_VERIFIE_DANS_MT5" else None


def _pieges(d: Path, racine: Path):
    """Tous les pièges déclarés dans outils/tests_pieges.py, et eux seuls, attrapés avec les juges actuels."""
    from outils import tests_pieges
    p = _dict(d / "pieges.json")
    pieges, attendus = _liste(p.get("pieges")), tests_pieges.noms_declares(racine / "outils" / "tests_pieges.py")
    noms = [x.get("nom") for x in pieges]
    rates = [x.get("nom") for x in pieges if x.get("attrape") is not True]
    absents, inconnus = sorted(set(attendus) - set(noms)), sorted({str(x) for x in noms} - set(attendus))
    juges = p.get("empreinte_juges") == empreintes.empreinte_globale(racine)
    ok = len(attendus) >= N_PIEGES_MIN and sorted(map(str, noms)) == sorted(attendus) and not rates and juges
    return ok, (f"{len(pieges) - len(rates)}/{len(attendus)} pièges déclarés attrapés ; ratés : {rates[:5] or 'aucun'} ; absents du rapport : {len(absents)} "
                f"{absents[:2] or ''} ; inconnus : {inconnus[:2] or 'aucun'} ; faits avec les juges actuels : {juges}")


def _niveau_prudent(d: Path, racine: Path):
    from outils import stats
    j = _dict(d / "niveau_prudent.json")
    pire = j.get("pire_scenario_plus_deux_erreurs") if isinstance(j.get("pire_scenario_plus_deux_erreurs"), dict) else {}
    defauts = [] if j.get("conforme") is True else ["mesure non conforme"]
    for cle, niveau, groupe in (("niveau_du_juge", stats.NIVEAU_PRUDENT, "long"), ("niveau_du_juge_series_courtes", stats.NIVEAU_PRUDENT_COURT, "court")):
        v = (pire.get(groupe) or {}).get(str(niveau))
        defauts += [] if j.get(cle) == niveau else [f"{cle} : {j.get(cle)} mesuré, {niveau} dans outils/stats.py"]
        defauts += [] if _nombre(v) and v <= j.get("faux_gains_max", 0) <= 0.05 else [f"pire scénario ({groupe}) : {v} de faux gains"]
    faits = j.get("empreintes") if isinstance(j.get("empreintes"), dict) else {}
    vieux = [f for f in ("outils/stats.py", "labo/mesures/niveau_prudent.py") if faits.get(f) != _sha(racine / f)]
    defauts += [f"mesure faite avec un autre {', '.join(vieux)}"] if vieux else []
    return not defauts, f"niveaux {stats.NIVEAU_PRUDENT} et {stats.NIVEAU_PRUDENT_COURT} (séries courtes) ; défauts : {defauts or 'aucun'}"


def _relectures(d: Path, racine: Path):
    j = _dict(d / "relecture_juges.json")
    rapports, rem = j.get("rapports"), _liste(j.get("remarques"))
    _exiger(isinstance(rapports, list) and rapports and all(_existe(x, racine) for x in rapports), "relecture_juges.json : rapports de relecture absents ou vides")
    ouvertes = [x.get("id") for x in rem if x.get("statut") not in ("corrigee", "ecartee")]
    sans_preuve = [x.get("id") for x in rem if not _texte(x.get("preuve"))]
    return bool(rem) and len({str(x.get("id")) for x in rem}) == len(rem) and not ouvertes and not sans_preuve, (
        f"{len(rapports)} rapports, {len(rem)} remarques ; non traitées : {ouvertes or 'aucune'} ; sans preuve écrite : {sans_preuve or 'aucune'}")


def _porte_1_avant_l_ouverture(reg: dict, racine: Path) -> bool:
    """La porte 1 était-elle franchie, et enregistrée dans git, avant l'ouverture des données scellées ?"""
    from outils import scelle
    ouvertures = reg.get("ouvertures") or []
    avec = [c for c, octets in empreintes.versions_git(scelle.REGISTRE) if (json.loads(octets).get("ouvertures") or [])]
    if len(ouvertures) != 1 or not avec:
        return False
    return any(j["quand"] < str(ouvertures[0].get("quand") or "") and _git(racine, "merge-base", "--is-ancestor", c, avec[-1])[0] == 0
               for c, j in _versions_de_porte(1, racine))


def _decoupage_scelle(racine: Path):
    from outils import scelle
    reg, d0 = scelle.lire_registre(), scelle.date_debut("scelle").isoformat()
    base = racine / "donnees" / "s1"
    fuite = [f.name for f in base.glob("*/*.npz") if f.stem.replace("_", "-") >= d0[:7]] if base.exists() else []
    vierge = reg.get("etat") == "VERROUILLE" and not reg.get("ouvertures")
    deja = not vierge and reg.get("etat") in ("OUVERT", "UTILISE") and _porte_1_avant_l_ouverture(reg, racine)
    return (vierge or deja) and not fuite, (f"état {reg.get('etat')} ; ouvertures {len(reg.get('ouvertures') or [])}" + (" (porte 1 franchie avant l'ouverture, dans git)" if deja else "")
                                            + f" ; fichiers scellés hors de leur dossier : {len(fuite)}")


def criteres_etape1(racine: Path = RACINE) -> list[dict]:
    d = racine / "rapports" / "etape1"
    return [_juger("Fiche des 14 indices (point, tick, contrat, lots, marge, distances, séances, pause, swaps, limites)", lambda: _fiches_des_indices(racine)),
            _juger("Historique de ticks le plus long possible, trous / doublons / heures contrôlés", lambda: _qualite(d, racine)),
            _juger("Moteur rapide vérifié ordre par ordre contre le moteur exact au tick", lambda: _calibrage(d / "calibrage_moteur.json", racine)),
            _juger("Moteur comparé trade par trade au testeur MT5", lambda: _moteur_contre_mt5(d, racine)),
            _juger("Pièges : témoin au hasard, lecture du futur, interdits, scellé, boucles, portes", lambda: _pieges(d, racine), False),
            _juger("Niveau de prudence de la borne basse choisi par la mesure", lambda: _niveau_prudent(d, racine)),
            _juger("Méthodes statistiques et juges relus par des sous-agents", lambda: _relectures(d, racine)),
            _juger("Découpage figé avant tout test, données scellées verrouillées", lambda: _decoupage_scelle(racine), False),
            _juger("Empreintes SHA-256 des juges enregistrées et intactes", lambda: _juges_intacts(racine), False)]


# ------------------------------------------------------------------ étape 9 : le fichier qui compile
def _texte_mt5(octets: bytes) -> str:
    """Journal de MetaTrader : UTF-16 le plus souvent, sinon UTF-8."""
    return octets.decode("utf-16" if octets[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-16-le" if octets[1:2] == b"\0" else "utf-8-sig", errors="replace")


def _compilation(d: Path, racine: Path):
    c = _dict(d / "compilation.json")
    faux = [k for k, f in (("sha256_mq5", "ScalpIA.mq5"), ("sha256_ex5", "ScalpIA.ex5")) if not _existe(f"mt5/{f}", racine) or c.get(k) != _sha(racine / "mt5" / f)]
    _exiger(not faux, f"compilation.json absent, ou {', '.join(faux)} ne sont pas les empreintes des fichiers de mt5/")
    journal = _fichier(c.get("journal"), racine)
    _exiger(journal and c.get("sha256_journal") == _sha(journal), "journal de compilation absent, ou sha256_journal faux")
    texte = _texte_mt5(journal.read_bytes())
    resultats = re.findall(r"(\d+) errors?, (\d+) warnings?", texte)
    _exiger(resultats and resultats[-1] == ("0", "0") and "ScalpIA.mq5" in texte, f"le journal ne dit pas « 0 errors, 0 warnings » pour ScalpIA.mq5 : {resultats[-1:] or 'aucun résultat'}")
    return c.get("erreurs") == 0 and c.get("avertissements") == 0, f"erreurs {c.get('erreurs')}, avertissements {c.get('avertissements')}, journal {c['journal']} relu"


def epreuve_antibug(nom: str, e: dict, racine: Path = RACINE):
    """Une épreuve anti-bug : réussie avec sa preuve, ou laissée au propriétaire si elle demande vraiment son compte."""
    x = next((x for x in _liste(e.get("epreuves")) if x.get("nom") == nom), {})
    _exiger(_sha(racine / "mt5" / "ScalpIA.ex5") is not None and e.get("sha256_ex5") == _sha(racine / "mt5" / "ScalpIA.ex5"), "épreuves absentes, ou faites avec un autre .ex5")
    if x.get("resultat") == PROPRIETAIRE:
        _exiger(nom in EPREUVES_DU_PROPRIETAIRE, "cette épreuve se fait sans compte : elle ne peut pas être laissée au propriétaire")
        _exiger(_texte(x.get("raison"), RAISON_MIN), f"raison écrite trop courte (au moins {RAISON_MIN} caractères)")
        return True, f"{PROPRIETAIRE} : {x['raison']}", f"à faire par le propriétaire : {x['raison']}"
    return x.get("resultat") == REUSSI and _existe(x.get("preuve"), racine), f"{x.get('resultat')} ; preuve : {x.get('preuve')}"


def _relecture_du_code(d: Path, racine: Path):
    r = _dict(d / "relecture_code.json")
    rem = _liste(r.get("remarques"))
    ouvertes = [x.get("id") for x in rem if x.get("statut") not in ("corrigee", "ecartee")]
    _exiger(_existe(r.get("rapport"), racine) and isinstance(r.get("remarques"), list) and len(rem) == len(r["remarques"]), "relecture_code.json ou son rapport absent")
    _exiger(r.get("sha256_mq5_relu") == _sha(racine / "mt5" / "ScalpIA.mq5"), "le code relu n'est pas le ScalpIA.mq5 livré")
    return not ouvertes, f"{len(rem)} remarques, non traitées : {ouvertes or 'aucune'}"


def criteres_etape9(racine: Path = RACINE) -> list[dict]:
    d = racine / "rapports" / "etape9"
    e = _dict(d / "epreuves.json")
    return [_juger("Un seul fichier ScalpIA.mq5, compilé sans erreur ni avertissement, ScalpIA.ex5 fourni", lambda: _compilation(d, racine), False),
            *(_juger(f"Épreuve anti-bug : {nom}", lambda nom=nom: epreuve_antibug(nom, e, racine)) for nom in EPREUVES_ANTIBUG),
            _juger("Relecture ligne par ligne par un sous-agent qui n'a pas écrit le code", lambda: _relecture_du_code(d, racine)),
            _juger("Juges intacts", lambda: _juges_intacts(racine), False)]


# ------------------------------------------------------------------ étape 10 : l'épreuve finale
def scelle_une_fois(racine: Path = RACINE):
    """Une seule ouverture, avec le bot livré, et un registre enregistré tel quel dans git."""
    from outils import scelle
    reg = scelle.lire_registre()
    ouv = _liste(reg.get("ouvertures"))
    ex5 = _sha(racine / "mt5" / "ScalpIA.ex5")
    _exiger(reg.get("etat") == "UTILISE" and len(ouv) == 1, f"état {reg.get('etat')}, {len(ouv)} ouverture(s) ; attendu : UTILISE, une ouverture")
    _exiger(ex5 is not None and ouv[0].get("empreinte_bot") == ex5, "le bot figé à l'ouverture n'est pas le ScalpIA.ex5 livré")
    _exiger(empreintes.tete_git(scelle.REGISTRE) == scelle.REGISTRE.read_bytes(), "le registre du scellé n'est pas enregistré tel quel dans git (git add, git commit)")
    return f"une ouverture, le {ouv[0].get('quand')}, bot figé = .ex5 livré, registre enregistré dans git"


def verdict_inscrit(vj: dict, racine: Path = RACINE):
    """Le verdict présenté est le premier et le seul inscrit au registre pendant l'ouverture."""
    from outils import scelle, verdict_final
    reg = scelle.lire_registre()
    v = reg.get("verdict") if isinstance(reg.get("verdict"), dict) else {}
    table = _dict(racine / "rapports" / "etape10" / "epreuve" / "epreuve.json").get("table")
    sha = (vj.get("pieces") or {}).get(table)
    _exiger(v, "aucun verdict inscrit au registre pendant l'ouverture")
    _exiger(isinstance(sha, str) and v.get("empreinte_table") == sha and v.get("verdict") == vj.get("verdict"), "verdict ou liste d'ordres différents de l'unique inscription au registre")
    _exiger(v.get("empreinte_bot") == _sha(racine / "mt5" / "ScalpIA.ex5"), "verdict inscrit pour un autre bot")
    refusee = (vj.get("score") or {}).get("verdict") not in (None, "OK")          # liste refusée par le juge du score : aucun témoin à tirer
    _exiger(vj.get("tirages") == verdict_final.TIRES or (refusee and vj["verdict"] == verdict_final.NON_VALIDE), f"témoins « {vj.get('tirages')} » : le verdict doit venir de tirages faits pendant l'ouverture")
    refus = reg.get("nb_refus_verdict") or 0
    return True, f"{v['verdict']}, inscrit le {v.get('quand')} ; autres verdicts tentés et refusés : {refus}", f"{refus} autre(s) verdict(s) tenté(s) et refusé(s) pendant l'épreuve" if refus else None


def verdict_recalcule(vj: dict, racine: Path = RACINE) -> dict:
    """Le verdict refait sans le marché à partir des pièces gardées au registre. Refus si une pièce a bougé."""
    from outils import scelle, verdict_final
    dossier = racine / "rapports" / "etape10" / "epreuve"
    _exiger(vj and (dossier / "epreuve.json").exists(), "verdict.json ou dossier de l'épreuve absent")
    gardees = scelle.lire_registre().get("pieces_epreuve") or {}
    changees = [k for k, h in gardees.items() if _sha(dossier / k) != h]
    oubliees = [k for k, h in (vj.get("pieces") or {}).items() if h and gardees.get(k) != h]
    _exiger(gardees and vj.get("pieces") and not changees and not oubliees, f"pièces absentes du registre, ou changées depuis la fermeture du scellé : {changees + oubliees or 'aucune pièce gardée'}")
    _exiger(vj.get("juge") == "outils/verdict_final.py" and vj.get("empreinte_juges") == empreintes.empreinte_globale(racine), "verdict rendu par d'autres juges")
    relu = verdict_final.relire(dossier, vj)
    _exiger(relu["ok"], f"verdict enregistré {vj.get('verdict')}, recalculé {relu.get('verdict')} : {relu['ecarts']}")
    return relu


def criteres_etape10(racine: Path = RACINE) -> list[dict]:
    vj = _dict(racine / "rapports" / "etape10" / "verdict.json")
    return [_juger("Données scellées utilisées une seule fois, avec le bot figé", lambda: scelle_une_fois(racine), False),
            _juger("Verdict inscrit une seule fois au registre du scellé", lambda: verdict_inscrit(vj, racine), False),
            _juger("Le verdict vient du calcul", lambda: f"recalculé par la porte : {verdict_recalcule(vj, racine)['verdict']}", False),
            _juger("Juges intacts", lambda: _juges_intacts(racine), False)]


# ------------------------------------------------------------------ évaluation
_CACHES_VIDES: set[str] = set()


def _vider_les_caches(racine: Path) -> str:
    """Avant de juger : aucun code compilé d'avance ne remplace la source d'un juge (une fois par programme et par dossier)."""
    truques = empreintes.caches_truques(racine)
    _exiger(not truques, f"caches qui ne viennent pas de leur source : {truques[:5]} (python outils/empreintes.py ; effacer ces fichiers)")
    if str(racine) not in _CACHES_VIDES:
        empreintes.vider_caches(racine)
        _CACHES_VIDES.add(str(racine))
    return "caches de Python et du moteur vidés avant de juger"


def _livraison(racine: Path) -> list[dict]:
    from outils import verifier_livraison
    return [_ligne(x["ligne"], x["ok"], x["detail"], False, x.get("mention")) for x in verifier_livraison.verifier(racine)["lignes"]]


def evaluer(n: int, racine: Path = RACINE, liens: bool = False) -> dict:
    """Toutes les lignes de la porte n. `liens` : relecture légère (journaux, fichiers, score recalculé), sans relancer les juges
    lourds ; c'est ainsi qu'une porte est relue par la suivante et par la livraison (étapes 2 à 7)."""
    if n not in range(1, 12):
        raise SystemExit("étape inconnue (1 à 11)")
    racine = Path(racine)
    lignes = [_juger("Caches des juges vidés", lambda: _vider_les_caches(racine), False), *_communes(n, racine, liens)]
    if n in ETAPES_OPTIMISATION:
        lignes += criteres_optimisation(n, racine, liens)
    elif n == 11:
        lignes += _livraison(racine)
    else:
        lignes += [_juger("0. Porte précédente franchie avec les juges actuels", lambda: _porte_precedente(n, racine), False)] if n > 1 else []
        lignes += {1: criteres_etape1, 9: criteres_etape9, 10: criteres_etape10}[n](racine)
    tout = all(x["ok"] for x in lignes)
    limite = None if tout or n not in ETAPES_OPTIMISATION else limite_atteinte(n, lignes, racine)
    return {"etape": n, "lignes": lignes, "franchie": bool(tout or limite is not None), "tout_vrai": tout,
            "limite_atteinte": limite, "mentions": [x["mention"] for x in lignes if x.get("mention")]}


def _enregistrer(res: dict, racine: Path = RACINE) -> str | None:
    """Écrit porte_<n>.json si la porte est franchie, ou si elle se referme. Rend ce qui a été écrit."""
    f = racine / "rapports" / "portes" / f"porte_{res['etape']}.json"
    if not res["franchie"] and not f.exists():
        return None
    try:
        essais = boucle.compte_essais()
    except (Exception, SystemExit) as e:  # noqa: BLE001 — une porte fermée se consigne même avec un compteur abîmé
        essais = {"erreur": f"{type(e).__name__} : {e}"[:200]}
    res = res | {"quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "empreinte_juges": empreintes.empreinte_globale(racine),
                 "commit": _commit(racine), "juge": "outils/porte.py", "essais": essais}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    return f"{f.relative_to(racine)} écrit ({'franchie' if res['franchie'] else 'refermée'}) : à enregistrer dans git"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etape", type=int)
    p.add_argument("--sans-enregistrer", action="store_true", help="évaluer sans écrire rapports/portes/porte_<N>.json")
    a = p.parse_args()
    res = evaluer(a.etape)
    print(f"PORTE DE L'ÉTAPE {a.etape}")
    for x in res["lignes"]:
        print(("  [VRAI] " if x["ok"] else "  [FAUX] ") + x["ligne"] + " — " + x["detail"])
        if x.get("mention"):
            print("         MENTION : " + x["mention"])
    if res["tout_vrai"]:
        print("PORTE FRANCHIE : tout est vrai.")
    elif res["limite_atteinte"]:
        print("PORTE FRANCHIE PAR « LIMITE ATTEINTE » : " + ", ".join(res["limite_atteinte"]["lignes"]))
        print("  " + res["limite_atteinte"]["explication"])
    else:
        print("PORTE FERMÉE.")
    ecrit = None if a.sans_enregistrer else _enregistrer(res)
    if ecrit:
        print(ecrit)
    return 0 if res["franchie"] else 1


if __name__ == "__main__":
    sys.exit(main())
