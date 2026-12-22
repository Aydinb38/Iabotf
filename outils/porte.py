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
     "generateur": "labo.experiences.x:decider"                             ce qui refabrique les décisions (voir LE GÉNÉRATEUR),
     "config_champion": "rapports/.../config.json"                          tous ses réglages chiffrés,
     "voisins": [{"parametre": "tp", "valeur": 10, "table": "rapports/.../tp_10.parquet"}, ...],   (et "config" s'il a ses modèles)
     "bornes": {"pause_s": {"cote": "basse", "raison": "..."}}, "sans_voisin": null,
     "controle": "rapports/.../controle.parquet", "decisions_controle": "rapports/.../controle.npz"   zone de contrôle,
     "relances": [{"commande": "python ... {sortie}", "enregistre": "rapports/.../ordres.parquet"}, ...]}
« relances » couvre au moins la liste du champion, la liste de contrôle et chaque liste de voisin, ainsi que les pièces
chiffrées de l'étape (sauf raison écrite, voir plus bas). « periode » est une des deux fenêtres de
labo/config/periodes_jugees.json (D108), et « symbole » l'indice des tours couronnés. La fiche sert telle quelle d'entrée à outils/stabilite.py.

LE GÉNÉRATEUR est une fonction `decider(m, config=None)` : le marché et la configuration, rien d'autre. Sans configuration il lit
la sienne (fichier déclaré dans `decider.fichiers`). La porte le relance avec la configuration du champion, puis avec celle de chaque
voisin (un seul réglage changé) : les listes d'ordres de la fiche doivent en sortir. Il lit chaque réglage par son nom, `config["tp"]` ;
un nom absent, une valeur par défaut, une configuration déroulée ou copiée sont refusés. `max_positions` est celui de `decider.portefeuille`.
Limite connue : un générateur écrit pour reconnaître ce contrôle et le tromper n'est pas vu ; les nombres écrits dans son code sont
affichés pour être relus. Un voisin dont le réglage change l'apprentissage a sa propre "config", qui nomme ses modèles.

ÉTAPES D'OPTIMISATION (2 à 8). « Tour jugé » : tour fermé où la décision du juge sur un candidat est inscrite.
  0. Porte précédente  la porte n − 1 est relue « par liens » : son fichier est celui de git, les juges sont les mêmes, ses
                       journaux et le score de son champion sont recalculés ; l'étape n'a pas commencé avant elle.
  1. Alternatives      au moins MIN_TOURS tours jugés et MIN_FAMILLES familles d'idées vraiment différentes. Ici, au plateau et pour la
                       « limite atteinte », les familles sont celles que le défi a regroupées (deux noms pour une même idée = une
                       famille, D109), jamais plus que ce que compte `meme_nom` ; un nom non rangé par le défi ne compte pas.
  2. Plateau           les PLATEAU_TOURS derniers tours jugés (au moins PLATEAU_FAMILLES familles) n'améliorent plus le score.
                       Ni le point de départ, ni un tour sans candidat, ni une comparaison hors de portée n'y comptent ; un
                       progrès refusé par le chercheur, ou un tour ouvert, rend la ligne fausse. Une liste gagnante au score mais
                       annulée par la machine pour un recul non annoncé (§5) n'est ni un progrès, ni un tour du plateau : son
                       tour est cité, et ne compte pas. Une liste « candidat » écartée sans cette trace est un progrès caché.
  3. Défi              defi.json : un sous-agent neuf a cherché mieux ou une erreur APRÈS le dernier couronnement ; chacune de
                       ses propositions a son tour fermé (ou une raison écrite) ; chaque erreur est corrigée ou réfutée. Il porte
                       "familles": [{"groupe": "cassure d'un niveau", "noms": ["cassure", "cassure matinale"], "raison": "..."}, ...] :
                       un nom dans un seul groupe, une raison d'au moins 20 caractères et trois mots.
  4. Stabilité         outils/stabilite.py relancé ; le regard sur la zone de contrôle n'est inscrit qu'une fois.
  5. Reproductibilité  outils/reproduire.py relancé. Rien d'autre ne doit tourner dans le projet pendant ce temps.
  6. Juges intacts     empreintes inchangées, compteur des essais jamais diminué.
  7. Nombre d'essais   le champion résiste à la correction du nombre de variantes de l'étape, lu dans le compteur.
  Périodes jugées      tours, champion, classement et pièces sont jugés sur une fenêtre fixée d'avance ; historique court : la courte ;
                       historique long : la longue (la courte seulement face à un champion à historique court).
  Indice et levier     champion, tours jugés et rapports des juges portent leur indice et le levier que le compte y donne.
  Essais inscrits      le rapport de chaque tour jugé dit ses variantes (« essais », au moins 1), et le compteur les porte sous ce
                       tour (D110). Limite : des listes notées hors de tout tour et de tout banc, et tues, ne se voient pas.
  + champion lié au journal des boucles, comparaison refaite, tours tels qu'à leur ouverture, témoin, causalité (recherche et
    contrôle), rejeu au tick, journaux jamais raccourcis, données gelées, et les pièces propres à l'étape.

PIÈCES PROPRES. Chaque pièce .json porte `empreinte_juges`, `sha256_champion` et `periode` (celle du champion), et figure dans « relances », ou explique dans
`non_relancee` (40 caractères au moins) pourquoi la refaire est trop long. Contenu attendu : voir PIECES.

LIMITE ATTEINTE (§2) : rapports/etape<N>/limite_atteinte.json {"lignes": [...], "explication": "...", "preuves": [...]}
permet de passer si seules des lignes négociables restent fausses après LIMITE_TOURS tours jugés dans LIMITE_FAMILLES
familles. Chaque preuve est le rapport d'un tour jugé de l'étape. « Le champion bat les deux témoins au hasard » peut être excusé (D099) :
cela dit si le bot est bon, pas si le chiffre est vrai ; à partir de l'étape 3 il faut alors des tours jugés sur au moins LIMITE_INDICES
indices, dont celui du champion (l'indice est celui que la machine à boucles a écrit) ; à l'étape 2, le classement en tient lieu : les deux lignes ne s'excusent donc
jamais ensemble. Un témoin
qui n'a pas pu juger, ou contredit par son rapport, ne s'excuse pas. La porte affiche chaque ligne excusée, porte_<N>.json la garde, et
VERDICT.md la cite en tête (outils/verifier_livraison.py). À l'étape 10, rien ne s'excuse. Jamais négociables : la porte précédente, le
défi, un tour ouvert, un progrès caché, la fiche, la causalité (recherche et contrôle), la configuration et les voisins, la liste de
contrôle, le rejeu au tick, la reproductibilité, les périodes, les indices, les juges, les journaux, les essais inscrits.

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
LIMITE_INDICES = 2                               # indices essayés à partir de l'étape 3 quand le champion ne bat pas le hasard (D099)
RAISON_MIN, MOTS_MIN = 40, 3                     # une raison écrite : caractères, et mots différents (comme outils/boucle.py)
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
RECUL = getattr(boucle, "RECUL", "recul non annoncé")     # décision écrite par la machine à boucles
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


def _raison(x, mini: int = RAISON_MIN) -> bool:
    """Une raison écrite : assez longue, et faite de vrais mots (« ----- » ou un mot répété n'expliquent rien)."""
    return _texte(x, mini) and len(set(re.findall(r"[^\W\d_]{2,}", x.lower()))) >= MOTS_MIN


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


def _defauts_du_juge_lance(t: dict, racine: Path) -> list[str]:
    """Un progrès d'une étape sans liste d'ordres (1, 9, 10, 11) : le juge que la machine a lancé elle-même, relu dans ses traces."""
    x = t.get("juge_lance") or {}
    script = x.get("juge")
    if script not in boucle.JUGES_LANCES or t["etape"] not in boucle.JUGES_LANCES[script][2] or script not in empreintes.JUGES:
        return ["aucun juge figé lancé par la machine"]
    d = [] if x.get("code") == 0 and _texte(x.get("projet")) and SHA.fullmatch(str(x["projet"])) else ["code de retour ou état du projet absent"]
    trace = _dict(racine / str(x.get("trace")))
    d += [] if trace and trace == {k: v for k, v in x.items() if k != "trace"} else ["la trace gardée par la machine manque ou dit autre chose"]
    if boucle.JUGES_LANCES[script][1] is not None:                   # ce juge écrit un rapport : sa copie est celle du lancement
        *cles, valeur = boucle.JUGES_LANCES[script][0]
        lu = _json(racine / str(x.get("rapport")))
        for c in cles:
            lu = lu.get(c) if isinstance(lu, dict) else None
        d += [] if _texte(x.get("rapport")) and _sha(racine / x["rapport"]) == x.get("sha256_rapport") and type(lu) is type(valeur) and lu == valeur \
            else ["la copie du rapport de ce juge manque, a changé, ou ne dit pas « bon »"]
    return d


def _tours_tels_qu_ouverts(n: int, racine: Path):
    """Chaque tour des étapes 1 à n est tel que la machine l'a ouvert (empreinte gardée au compteur des essais), aucun n'a disparu, et
    chaque progrès sans liste d'ordres vient d'un juge que la machine a lancé."""
    from outils import essais
    tours, ouvertures = [t for t in boucle.lire_journal() if t["etape"] <= n], boucle._ouvertures(essais.lire())
    d = [f"tour {t['id']} : son ouverture n'est pas au compteur des essais" for t in tours if t["id"] not in ouvertures]
    d += [f"tour {t['id']} : ce qu'il annonçait a changé depuis son ouverture" for t in tours
          if t["id"] in ouvertures and ouvertures[t["id"]][1] != boucle._empreinte_ouverture(t) and t.get("verdict") != "PANNE"]
    connus = {t["id"] for t in boucle.lire_journal()}
    d += [f"tour {i} : ouvert, puis disparu du journal" for i in sorted(set(ouvertures) - connus)]
    d += [f"tour {t['id']} : {x}" for t in tours if t["etape"] in boucle.ETAPES_SANS_SCORE and t.get("verdict") == "AMÉLIORÉ" for x in _defauts_du_juge_lance(t, racine)]
    return not d, " ; ".join(d[:4]) if d else f"{len(tours)} tours relus"


def _communes(n: int, racine: Path, liens: bool) -> list[dict]:
    complet = n in (1, 10, 11) and not liens
    return [_juger("Registres et journaux prolongent leurs versions de git", lambda: _registres_prolonges(n, racine), False),
            _juger("Tours tels qu'à leur ouverture, juges lancés par la machine", lambda: _tours_tels_qu_ouverts(n, racine), False),
            _juger("Données de marché identiques à celles du gel", lambda: _donnees_gelees(racine, complet), False)]


# ------------------------------------------------------------------ chaîne des portes
def defauts_des_lignes_gardees(n: int, j: dict, relues: list[dict]) -> list[str]:
    """Le fichier porte_<n>.json contient-il toutes les lignes de la porte, toutes vraies sauf celles de sa « limite atteinte » ?
    `relues` : les lignes de la relecture légère ; celles des juges lourds, qu'elle ne refait pas, sont dans LIGNES_LOURDES."""
    gardees = _liste(j.get("lignes"))
    noms = [x.get("ligne") for x in gardees]
    attendues = [x["ligne"] for x in relues]
    attendues += [x for x in noms_des_lignes_lourdes(n) if x not in attendues]
    d = [] if sorted(map(str, noms)) == sorted(attendues) else [f"les lignes gardées ne sont pas celles de la porte ({len(noms)} au lieu de {len(attendues)})"]
    fausses = [x.get("ligne") for x in gardees if x.get("ok") is not True]
    limite = j.get("limite_atteinte") if isinstance(j.get("limite_atteinte"), dict) else {}
    permises = limite.get("lignes") if isinstance(limite.get("lignes"), list) else []
    d += [] if sorted(map(str, fausses)) == sorted(map(str, permises)) else [f"lignes fausses gardées {fausses[:4]}, lignes de la limite atteinte {permises[:4]}"]
    jamais = [x.get("ligne") for x in gardees if x.get("ok") is not True and x.get("negociable") is not True]
    d += [f"lignes fausses qui ne se négocient jamais : {jamais[:4]}"] if jamais else []
    return d + ([] if j.get("tout_vrai") is (not fausses) else ["« tout_vrai » ne dit pas ce que disent les lignes"])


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
    defauts = defauts_des_lignes_gardees(n, j, r["lignes"])
    _exiger(not defauts, f"porte_{n}.json : " + " ; ".join(defauts))
    _exiger(r["limite_atteinte"] or not j.get("limite_atteinte"), f"porte_{n}.json : la « limite atteinte » qui l'a ouverte n'est plus prouvée")
    excusees = set(j["limite_atteinte"]["lignes"]) if r["limite_atteinte"] and j.get("limite_atteinte") else set()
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


def _defauts_des_groupes(j: dict) -> list[str]:
    """Le champ « familles » de defi.json : [{"groupe", "noms", "raison"}, ...], un nom dans un seul groupe (D109)."""
    groupes = _liste(j.get("familles"))
    if not groupes:
        return ["« familles » absent, vide ou mal formé : le défi doit regrouper les familles des tours jugés (groupe, noms, raison)"]
    d = [f"groupe n° {i} : {{groupe, noms, raison}} attendu, avec une raison d'au moins 20 caractères" for i, g in enumerate(groupes, 1)
         if not (_texte(g.get("groupe")) and isinstance(g.get("noms"), list) and g["noms"] and all(_texte(x) for x in g["noms"]) and _raison(g.get("raison"), 20))]
    if d:
        return d
    noms = [x for g in groupes for x in sorted({boucle._norme(y) for y in g["noms"]})]
    d += [f"« {x} » est dans deux groupes" for x in sorted({x for x in noms if noms.count(x) > 1})]
    titres = [boucle._norme(g["groupe"]) for g in groupes]
    return d + [f"deux groupes s'appellent « {x} »" for x in sorted({x for x in titres if titres.count(x) > 1})]


def _familles(tours: list[dict], n: int, racine: Path) -> tuple[list[str], list[str]]:
    """(familles vraiment différentes de ces tours, familles que le défi n'a pas rangées). Deux noms comptent pour une famille si le défi
    les a mis dans le même groupe, ou si outils/boucle.py les dit identiques (`meme_nom`) ; un nom que le défi n'a pas rangé ne compte pas."""
    j = _dict(Path(racine) / "rapports" / f"etape{n}" / "defi.json")
    groupes = [] if _defauts_des_groupes(j) else j["familles"]
    vues: list[tuple[set, list[str]]] = []                           # (groupes réunis, noms réunis) : l'ordre des tours n'y change rien
    absentes: list[str] = []
    for nom in dict.fromkeys(t["famille"] for t in tours):
        siens = {i for i, x in enumerate(groupes) if boucle._norme(nom) in [boucle._norme(y) for y in x["noms"]]}
        absentes += [] if siens else [nom]
        memes = [v for v in vues if v[0] & siens or any(boucle.meme_nom(nom, x) for x in v[1])]
        vues = [v for v in vues if v not in memes] + [(siens.union(*(v[0] for v in memes)), [nom, *(x for v in memes for x in v[1])])]
    return [groupes[min(g)]["groupe"] for g, _ in vues if g], absentes


def _dire_familles(f: list[str], absentes: list[str]) -> str:
    return f"{len(f)} familles ({', '.join(f) or 'aucune'})" + (f", non rangées par le défi donc pas comptées : {', '.join(absentes)}" if absentes else "")


def _alternatives(n: int, racine: Path):
    juges = [t for t in _tours(n) if _juge(t)]
    f, absentes = _familles(juges, n, racine)
    return len(juges) >= MIN_TOURS and len(f) >= MIN_FAMILLES, f"{len(juges)} tours jugés, {_dire_familles(f, absentes)} ; exigé : {MIN_TOURS} tours, {MIN_FAMILLES} familles"


def _recul_non_annonce(t: dict) -> bool:
    """Liste gagnante au score mais annulée par la machine à boucles, parce qu'une autre mesure recule sans que l'ouverture du tour
    l'ait annoncé (§5). La trace est au journal : le jugement de cette liste, et la raison de la fermeture."""
    dits = [x.get("decision") for x in _liste(t.get("jugements")) if x.get("empreinte") == t.get("empreinte_table")]
    return t.get("verdict") != "AMÉLIORÉ" and t.get("decision_du_juge") == "candidat" and RECUL in dits and _texte(t.get("raison_de_la_fermeture"))


def _ligne_plateau(n: int, racine: Path) -> dict:
    """Un tour ouvert ou un progrès caché n'est pas un plateau manqué : c'est une étape pas finie, jamais négociable."""
    etat = {"negociable": True}

    def plateau():
        tours = _tours(n)
        couronnes = [i for i, t in enumerate(tours) if t.get("verdict") in ("AMÉLIORÉ", boucle.DEPART)]
        depuis = tours[couronnes[-1] + 1:] if couronnes else tours
        ouverts = [t["id"] for t in tours if not t.get("verdict")]
        caches = [t["id"] for t in tours if t.get("progres_refuse_par_le_chercheur")]     # la boucle lève la marque si ce progrès est couronné depuis
        caches += [t["id"] for t in depuis if t.get("decision_du_juge") == "candidat" and not _recul_non_annonce(t) and t["id"] not in caches]
        reculs = [t["id"] for t in depuis if _recul_non_annonce(t)]
        etat["negociable"] = not ouverts and not caches
        derniers = [t for t in depuis if _juge(t) and not _hors_de_portee(t) and not _recul_non_annonce(t)][-PLATEAU_TOURS:]
        f, absentes = _familles(derniers, n, racine)
        ok = len(derniers) == PLATEAU_TOURS and len(f) >= PLATEAU_FAMILLES and not ouverts and not caches
        return ok, (f"{len(derniers)} derniers tours jugés sans progrès ({[t['id'] for t in derniers]}) dans {_dire_familles(f, absentes)} ; exigé : {PLATEAU_TOURS} tours, "
                    f"{PLATEAU_FAMILLES} familles ; tours encore ouverts : {ouverts or 'aucun'} ; progrès refusés par le chercheur : {caches or 'aucun'} ; "
                    f"gains annulés pour un recul non annoncé (ni plateau, ni progrès) : {reculs or 'aucun'}")

    x = _juger("2. Plateau", plateau)
    return {**x, "negociable": etat["negociable"]}


def _proposition_traitee(p: dict, par_id: dict, quand: str) -> bool:
    t = par_id.get(p.get("tour"))
    teste = bool(t) and bool(t.get("verdict")) and t["verdict"] != "PANNE" and t.get("debut", "") >= quand
    return teste or _raison(p.get("ecartee"), 20)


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
    groupes = _defauts_des_groupes(j)
    _exiger(not groupes, " ; ".join(groupes[:3]))
    par_id = {t["id"]: t for t in _tours(n)}
    manques = [str(p.get("id")) for p in props if not _proposition_traitee(p, par_id, quand)]
    manques += [f"erreur {e.get('id')}" for e in errs if e.get("statut") not in ("corrigee", "infondee")
                or not (_existe(e.get("preuve"), racine) or _raison(e.get("preuve")))]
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


def _tours_a_juger(n: int) -> list[dict]:
    """Les tours jugés de l'étape, et la toute première liste (un point de départ noté, que rien n'a comparé)."""
    return [t for t in _tours(n) if _juge(t) or (t.get("verdict") == boucle.DEPART and n == boucle.PREMIERE_ETAPE_NOTEE)]


def _meme_compte(qui: str, x: dict, attendu: dict) -> list[str]:
    return [f"{qui} : {k} {x.get(k)!r} au lieu de {v!r}" for k, v in attendu.items() if x.get(k) != v]


def _indices_et_leviers(n: int, m: dict, d: Path):
    """Le champion, chaque tour jugé et chaque rapport de juge disent leur indice, et le levier que le compte donne dessus. Un tour jugé
    sur un autre indice que celui du champion garde le sien."""
    from outils import score
    champion, defauts = score.compte_de(m["symbole"]), []
    c, t = _fichier_periode(n)
    defauts += _meme_compte("champion d'etat.json", c, champion) + _meme_compte(f"tour couronné {t['id']}", t, champion)
    for x in _tours_a_juger(n):
        if x.get("indice") is None:
            defauts.append(f"tour {x['id']} : jugé sans son indice (outils/boucle.py ouvrir --indice)")
        else:
            defauts += _meme_compte(f"tour {x['id']}", x, score.compte_de(x["indice"]))
    for nom in ("temoin.json", "causalite.json", "rejeu_ticks.json", "stabilite.json"):
        defauts += _meme_compte(nom, _dict(d / nom), champion) if (d / nom).exists() else []
    essayes = sorted({str(x.get("indice")) for x in _tours_a_juger(n)})
    return not defauts, " ; ".join(defauts[:4]) if defauts else f"champion sur {champion['indice']}, levier {champion['levier_max']:g} ; indices des tours jugés : {', '.join(essayes)}"


def _fenetres_jugees(n: int, m: dict, d: Path, racine: Path):
    """Tout ce qui est jugé l'est sur une fenêtre fixée d'avance (labo/config/periodes_jugees.json, D108) : les tours, le champion, le
    classement et les pièces chiffrées."""
    defauts, fenetres = [], boucle.protocoles(racine)
    for x in _tours_a_juger(n):
        battu = x.get("champion_battu") if isinstance(x.get("champion_battu"), dict) else {}
        refus = boucle.refus_de_fenetre(x.get("periode"), x.get("indice"), racine, battu.get("indice"))
        defauts += [f"tour {x['id']} : {refus}"] if refus else []
    refus = boucle.refus_de_fenetre(_periodes(m.get("periode")), m.get("symbole"), racine)
    defauts += [f"champion : {refus}"] if refus else []
    classement = _dict(d / "classement.json") if n == 2 else {}
    if classement:
        periodes = classement.get("periodes") if isinstance(classement.get("periodes"), dict) else {}
        defauts += [] if periodes else ["classement.json : « periodes » absent"]
        defauts += [f"classement.json, « periodes » : {k} = {x}, ce n'est pas ce protocole" for k, x in periodes.items() if k not in fenetres or _periodes(x) != [list(fenetres[k])]]
        for x in _liste(classement.get("classement")):
            court, dit = boucle.historique_court(x.get("indice"), racine), [c for c in ("table", "score", "verdict") if x.get(f"{c}_long") is not None]
            defauts += [f"classement.json : {x.get('indice')} a un historique court, il n'a pas de score sur le protocole long"] if court and dit else []
            defauts += [f"classement.json : {x.get('indice')} a un historique long, son score sur le protocole long manque"] if not court and "table" not in dit else []
    for _, nom, _ in PIECES.get(n, []):
        piece = _dict(d / nom)
        defauts += [f"{nom} : « periode » {piece.get('periode')!r}, ce n'est pas la période jugée du champion"] if piece and (
            not isinstance(piece.get("periode"), list) or _periodes(piece["periode"]) != _periodes(m.get("periode"))) else []
    return not defauts, " ; ".join(defauts[:4]) if defauts else f"champion sur le protocole {boucle.protocole_de(_periodes(m['periode']), racine)} ; {len(_tours_a_juger(n))} tours sur une fenêtre fixée d'avance"


def _comparaison_inscrite(t: dict) -> None:
    """Une comparaison n'est crue que si la machine à boucles a gardé cette décision du juge, et, pour un gagnant, si le juge l'a
    inscrite lui-même au compteur des essais ; Refus sinon."""
    from outils import essais
    dites = [x.get("decision") for x in _liste(t.get("jugements")) if x.get("empreinte") == t.get("empreinte_table")]
    _exiger(t.get("decision_du_juge") in dites, f"tour {t['id']} : la décision {t.get('decision_du_juge')!r} n'est pas parmi les jugements gardés au journal ({dites or 'aucun'})")
    if t["decision_du_juge"] != "candidat":
        return
    paire = (t.get("empreinte_table"), (t.get("champion_battu") or {}).get("empreinte_table"))
    lignes = [x for x in essais.lire() if (x.get("empreinte"), x.get("champion")) == paire]
    decisions = [x["decision"] for x in lignes if x["genre"] == "decision"]
    _exiger(any(x["genre"] == "comparaison" for x in lignes) and decisions and decisions[-1] == t.get("decision_du_juge"),
            f"tour {t['id']} : cette comparaison (candidat) n'est pas celle inscrite au compteur des essais ({decisions[-1:] or 'aucune'})")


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
    _comparaison_inscrite(t)
    rapport = _dict(boucle.RACINE / str(t.get("comparaison")))
    entrees = rapport.get("entrees") if isinstance(rapport.get("entrees"), dict) else {}
    _exiger(entrees.get("sha256_candidat") == t["sha256_candidat"] and entrees.get("sha256_champion") == battu.get("sha256"),
            f"rapport de comparaison du tour {t['id']} absent, ou fait sur d'autres listes")

    def lire(sha, copie=None):
        copie = copie or next(iter(sorted((boucle.DOSSIER / "champions").glob(f"{sha}.*"))), None)
        f = boucle.RACINE / str(copie)
        _exiger(isinstance(sha, str) and _sha(f) == sha, f"copie de la liste {str(sha)[:12]} absente ou changée")
        return score.lire_table(f)

    _exiger(battu.get("periode"), f"tour {t['id']} : le journal ne dit pas sur quelle période la liste battue avait été jugée")
    jours, notes = (set(score.journees(boucle._vers_periode(x)).tolist()) for x in (t["periode"], battu["periode"]))
    _exiger(jours == notes, f"tour {t['id']} : la liste battue n'a pas été jugée sur les mêmes journées ({len(jours ^ notes)} de différence)")
    ref = entrees.get("sha256_reference")
    couronnees = {x.get("sha256_candidat"): x.get("indice") for x in boucle.lire_journal() if x.get("verdict") in ("AMÉLIORÉ", boucle.DEPART)}
    _exiger(ref is None or ref in couronnees, f"tour {t['id']} : la liste de référence du score officiel n'a jamais été couronnée")
    r = comparer.comparer(lire(t["sha256_candidat"], t.get("copie_table")), lire(battu.get("sha256"), battu.get("copie_table")), boucle._vers_periode(t["periode"]), n,
                          tr_reference=lire(ref) if ref else None, score_officiel=t.get("score_avant"), indice=t.get("indice"),
                          indice_champion=battu.get("indice"), indice_reference=couronnees.get(ref))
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
    attendu |= {k: relance[k] for k in ("indice", "levier_max") if k in relance}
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
    from outils import score
    return score.compte_de(m["symbole"]) | {"symbole": m["symbole"], "periode": _periodes(m["periode"]), "scenario": m["scenario"], "sha256_champion": m["sha256_champion"],
            "sha256_decisions": m["sha256_decisions"]}


def _relancer_temoin(n: int, m: dict, d: Path, racine: Path) -> tuple[bool, str]:
    """(bat-il le hasard, détail). Refus si le témoin n'a pas pu juger ce champion, ou si le rapport posé le contredit : cela ne
    s'excuse pas. « Ne bat pas le hasard », dit par un témoin mené au bout, peut l'être par « limite atteinte » (D099)."""
    from outils import essais, temoin
    dans_l_etape = max(1, essais.nombre_variantes(n))
    _, t = _fichier_periode(n)
    sc = _noter(racine / m["champion"], t["periode"], m["symbole"])
    avant = essais.variantes_d_origine(n, t["empreinte_table"], sc.get("sharpe_jour"), sc.get("n_jours"))
    r = temoin.juger_fichiers(m["symbole"], m["periode"], racine / m["decisions"], racine / m["champion"], scenario=m["scenario"], n_variantes=dans_l_etape, variantes_d_origine=avant)
    detail = f"valeur p = {r.get('p_valeur')} pour {dans_l_etape} variantes comptées dans l'étape" + (f" et {avant} dans les étapes d'où vient ce champion" if avant else "")
    _exiger(r.get("tirages_du_juge") is True, f"le témoin n'a pas pu juger ce champion : {r.get('raison') or detail}")
    _memes(r, m, _attendu(m) | {"memes_ordres_que_le_champion": True}, "témoin")
    contraire = _contredit("temoin.json", d, r, m, racine)
    _exiger(not contraire, str(contraire))
    lu = _dict(d / "temoin.json").get("n_variantes")
    _exiger(lu is None or (_nombre(lu) and lu >= dans_l_etape + avant), f"temoin.json corrigé de {lu} variantes, le compteur en dit {dans_l_etape + avant}")
    return r.get("bat_le_hasard") is True, f"relancé par la porte : {detail}" + ("" if r.get("bat_le_hasard") is True else f" ; ne bat pas le hasard : {r.get('raison') or ''}")


def _ligne_temoin(nom: str, f) -> dict:
    """Négociable seulement quand le témoin a pu juger : « ne bat pas le hasard » dit que le bot n'est pas bon, pas que le chiffre est faux."""
    etat = {"juge": False}

    def temoigner():
        r = f()
        etat["juge"] = True
        return r

    x = _juger(nom, temoigner)
    return {**x, "negociable": etat["juge"]}


def _relancer_causalite(m: dict, d: Path, racine: Path):
    from outils import causalite
    r = causalite.juger_fichiers(m["generateur"], m["symbole"], m["periode"], racine / m["decisions"], racine / m["champion"], n_coupes=N_COUPES_MIN, scenario=m["scenario"])
    texte = _verdict_de("causalite.json", d, r, m, racine, f"{r.get('n_coupes')} coupes, {r.get('n_ecarts')} écart(s)")
    _memes(r, m, _attendu(m) | {"memes_decisions_que_le_champion": True}, "causalité")
    _exiger(r["n_coupes"] >= N_COUPES_MIN, f"{r['n_coupes']} coupes (minimum {N_COUPES_MIN})")
    permises = (r.get("portefeuille") or {}).get("max_positions", 1)
    _exiger(permises == m["max_positions"], f"max_positions : {m['max_positions']} dans la fiche, {permises} dans le générateur (attribut « portefeuille »)")
    return texte


class Reglages(dict):
    """La configuration, telle que le générateur la reçoit : chaque réglage se lit par son nom. Lire un nom absent (même par `get`,
    même par `in`) ou dérouler la configuration est une erreur : une valeur par défaut cachée dans le code serait un réglage caché.
    `fautes` garde ces erreurs, même si le générateur les rattrape."""
    fautes: list = []

    def __init__(self, x: dict):
        super().__init__({k: _proteger(v) for k, v in x.items()})

    def __missing__(self, k):
        self.fautes.append(f"réglage « {k} » lu par le générateur, mais absent de sa configuration")
        raise KeyError(self.fautes[-1])

    def get(self, k, defaut=None):
        return self[k]

    def __contains__(self, k):
        self[k]                                                       # absent : la même erreur que pour une lecture
        return True

    def _derouler(self, *_a, **_k):
        self.fautes.append("le générateur déroule ou copie la configuration : lire chaque réglage par son nom, config[\"nom\"]")
        raise TypeError(self.fautes[-1])

    __iter__ = keys = items = values = copy = pop = setdefault = update = __or__ = __ror__ = __reduce_ex__ = _derouler


def _proteger(v):
    return Reglages(v) if isinstance(v, dict) else [_proteger(x) for x in v] if isinstance(v, list) else v


def config_voisine(config: dict, parametre: str, valeur) -> dict:
    """La configuration du champion où le seul réglage `parametre` (nom donné par outils/stabilite.py : « a.b[0] ») vaut `valeur`."""
    trouves = []

    def changer(nom: str, v):
        if isinstance(v, dict):
            return {k: changer(f"{nom}.{k}" if nom else str(k), x) for k, x in v.items()}
        if isinstance(v, list):
            return [changer(f"{nom}[{i}]", x) for i, x in enumerate(v)]
        if nom != parametre:
            return v
        trouves.append(nom)
        return str(valeur) if isinstance(v, str) else int(valeur) if isinstance(v, int) and float(valeur).is_integer() else valeur

    _exiger(_nombre(valeur), f"voisin {parametre!r} : valeur illisible {valeur!r}")
    neuve = changer("", config)
    _exiger(len(trouves) == 1, f"voisin : le réglage {parametre!r} n'est pas (ou pas une seule fois) dans la configuration du champion")
    return neuve


def _aplatir(v, nom: str = "") -> dict:
    if isinstance(v, (dict, list)):
        return {k: x for i, y in (v.items() if isinstance(v, dict) else enumerate(v)) for k, x in _aplatir(y, f"{nom}/{i}").items()}
    return {nom: v}


def _config_du_voisin(v: dict, config: dict, racine: Path) -> dict:
    """La configuration d'un voisin : celle du champion à un réglage près. Si ce réglage change l'apprentissage, le voisin a ses
    propres modèles : son fichier « config » ne peut différer que par ce réglage et par des noms de fichiers du projet."""
    attendue = config_voisine(config, v.get("parametre"), v.get("valeur"))
    if v.get("config") is None:
        return attendue
    f = _fichier(v["config"], racine)
    lue = _dict(f) if f else {}
    a, b = _aplatir(attendue), _aplatir(lue)
    faux = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k) and not (_existe(a.get(k), racine) and _existe(b.get(k), racine)))
    _exiger(lue and not faux, f"voisin {v.get('parametre')} = {v.get('valeur')} : sa configuration change autre chose que ce réglage ({', '.join(faux[:3]) or 'illisible'})")
    return lue


def _nombres_ecrits(source: str, fonction: str | None) -> list:
    """Nombres écrits dans le code d'un générateur (tout le module, ou une fonction), sauf ceux qui ne règlent rien (0, 1, 2)."""
    import ast
    arbre = ast.parse(source)
    noeuds = [x for x in ast.walk(arbre) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name == fonction] if fonction else [arbre]
    vus = {x.value for y in noeuds for x in ast.walk(y) if isinstance(x, ast.Constant) and isinstance(x.value, (int, float)) and not isinstance(x.value, bool)}
    return sorted(vus - {0, 1, 2})


def _contrat_du_generateur(generateur: str) -> dict:
    """Le générateur est-il de la forme f(marché, config), sans autre réglage ? Lu dans un processus neuf."""
    import inspect
    from outils import causalite

    def travail() -> dict:
        f = causalite._importer(generateur)
        p = list(inspect.signature(f).parameters.values())
        simples = len(p) == 2 and all(x.kind in (x.POSITIONAL_ONLY, x.POSITIONAL_OR_KEYWORD) for x in p) and p[1].default in (None, inspect.Parameter.empty)
        source = Path(inspect.getsourcefile(sys.modules[generateur.partition(":")[0]])).read_text(encoding="utf-8")
        return {"simple": simples, "parametres": [str(x)[:60] for x in p], "module": _nombres_ecrits(source, None), "fonction": _nombres_ecrits(source, generateur.partition(":")[2])}
    return causalite._a_neuf(travail)


def _appeler_regle(generateur: str, m: dict, config: dict):
    """Le générateur lancé avec CETTE configuration sur ce marché, dans un processus neuf, lectures fermées comme pour la causalité."""
    from outils import causalite, stabilite

    def travail():
        f, tentatives = causalite._importer(generateur), []
        declares = [*getattr(f, "fichiers", ()), *stabilite._textes(config, causalite.RACINE)[1]]
        try:
            with causalite.lectures_fermees(declares) as tentatives:
                return causalite._normaliser(f(causalite._copie(m), Reglages(config)), "t_dec")
        finally:
            if Reglages.fautes:
                raise ValueError(Reglages.fautes[0])
            if tentatives:
                raise causalite.RelectureRefusee(f"le générateur lit autre chose que le marché et sa configuration : {tentatives[0]}"[:400])
    return causalite._a_neuf(travail)


def _taille_unique(table) -> float | None:
    f = table["fraction"].to_numpy(dtype=float)
    return float(f[0]) if len(f) and float(f.max() - f.min()) <= 1e-9 * abs(float(f[0])) else None


COLONNES_DU_BOT = ("t_dec", "sens", "tp", "sl", "duree_max", "fraction")


def rejouer_les_reglages(generateur: str, symbole: str, periode, scenario: str, configs: dict, tables: dict, decisions: dict, regard=None) -> dict:
    """Pour chaque nom : la liste d'ordres `tables[nom]` sort-elle du générateur réglé par `configs[nom]` ? Le générateur est relancé
    mois par mois sur toute la période, puis outils/temoin.py rejoue ses décisions. Rend {nom : refus en clair, ou None}.
    `decisions` : celles du champion (sous le nom « champion ») ; elles disent sur quel marché (avec ou sans élan) il a joué."""
    import numpy as np
    from outils import causalite, score, temoin
    from outils.temps import jour_de_seance
    infos, periodes = causalite._decrire(generateur), _periodes(periode)
    periodes = [tuple(x) for x in periodes]
    per = periodes if len(periodes) > 1 else periodes[0]
    jd, prises, refus = jour_de_seance(decisions["t_dec"]), {nom: [] for nom in configs}, {}
    for premier, dernier in causalite._mois_de_la_periode(score.journees(per), periodes):
        du_mois = {c: v[(jd >= premier) & (jd <= dernier)] for c, v in decisions.items()}
        ecart = "aucun cours"
        for m in causalite._marches_des_journees(symbole, premier, dernier, infos["elan"], periodes, scenario, regard):
            if m["sec"].shape[0] == 0:
                continue

            def jouer(nom: str) -> tuple[dict, bool]:
                sortie = _appeler_regle(generateur, m, configs[nom])
                if sortie[0] is None or sortie[3]:
                    raise ValueError("sortie du générateur illisible : " + " ; ".join(sortie[3]))
                pris, avec_taille = causalite._decisions_prises(m, symbole, sortie, infos["regles"], _taille_unique(tables[nom]))
                j = jour_de_seance(pris["t_dec"])
                return {c: pris[c][(j >= premier) & (j <= dernier)] for c in COLONNES_DU_BOT}, avec_taille

            try:
                pris, avec_taille = jouer("champion")
                ecart = causalite._ecart_des_decisions(du_mois, pris, avec_taille)
            except Exception as e:  # noqa: BLE001 — un générateur qui refuse sa configuration est un refus écrit
                ecart = f"{type(e).__name__} : {e}"[:300]
            if ecart is None:
                break
        else:
            if du_mois["t_dec"].shape[0] == 0:
                continue
            return {"champion": f"réglé par sa configuration, le générateur ne redonne pas ses décisions ({causalite._iso(premier)} au {causalite._iso(dernier)}) : {ecart}"}
        prises["champion"].append(pris)
        for nom in (x for x in configs if x != "champion" and x not in refus):
            try:
                prises[nom].append(jouer(nom)[0])
            except Exception as e:  # noqa: BLE001
                refus[nom] = f"{type(e).__name__} : {e}"[:300]
    listes = {}
    for nom, morceaux in prises.items():
        o = {c: np.concatenate([x[c] for x in morceaux]) for c in morceaux[0]} if morceaux else {}
        if nom not in refus and not (o and o["t_dec"].shape[0]):
            refus[nom] = "le générateur ne prend aucun ordre"
        elif nom not in refus:
            fraction = o.pop("fraction")
            listes[nom] = (o, fraction, tables[nom])
    liens, _ = temoin.lier(symbole, periodes, listes, scenario=scenario, motif="réglages voisins du champion", regard_controle=regard)
    return {nom: refus.get(nom) or liens.get(nom) for nom in configs}


def lier_les_reglages(m: dict, racine: Path, periode=None, tables: dict | None = None, decisions: dict | None = None, regard=None) -> tuple[bool, str]:
    """La configuration de la fiche `m` pilote-t-elle le générateur, et chaque voisin sort-il du même générateur, à un réglage près ?
    `periode`, `tables`, `decisions` : ceux de l'épreuve finale (sinon, ceux de la fiche)."""
    from outils import rejouer_ticks, score
    config, voisins = _dict(racine / m["config_champion"]), _liste(m.get("voisins"))
    contrat = _contrat_du_generateur(m["generateur"])
    _exiger(contrat["simple"], f"générateur : f(marché, config) attendu, sans autre réglage ni valeur par défaut que None ; trouvé f({', '.join(contrat['parametres'])})")
    _exiger(voisins or not contrat["module"], f"« sans_voisin », mais le module du générateur contient des nombres : {contrat['module'][:8]} ; les écrire dans la configuration")
    configs = {"champion": config} | {f"{v.get('parametre')} = {v.get('valeur')}": _config_du_voisin(v, config, racine) for v in voisins}
    _exiger(len(configs) == len(voisins) + 1, "voisins : le même réglage à la même valeur y est deux fois")
    if tables is None:
        tables = {"champion": score.lire_table(racine / m["champion"])} | {f"{v['parametre']} = {v['valeur']}": score.lire_table(racine / v["table"]) for v in voisins}
    if decisions is None:
        o, fraction = rejouer_ticks.lire_decisions(racine / m["decisions"])
        decisions = {c: v for c, v in o.items() if c != "t_limite"} | {"fraction": fraction}
    _exiger(set(tables) == set(configs), f"les voisins ne sont pas ceux de la fiche : {sorted(set(tables) ^ set(configs))[:4]}")
    refus = rejouer_les_reglages(m["generateur"], m["symbole"], periode or m["periode"], m["scenario"], configs, tables, decisions, regard)
    faux = [f"{k} : {x}" for k, x in refus.items() if x]
    _exiger(not faux, " ; ".join(faux[:3]))
    return True, (f"générateur relancé avec la configuration du champion et {len(voisins)} voisins : mêmes listes d'ordres ; "
                  f"nombres écrits dans le code du générateur (à relire) : {contrat['fonction'][:12] or 'aucun'}")


def _relancer_reglages(m: dict, racine: Path):
    return lier_les_reglages(m, racine)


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
    _memes(r, m, {k: x for k, x in _attendu(m).items() if k in ("indice", "levier_max", "sha256_champion", "periode")}, "stabilité")
    c = r["controle"]
    _exiger(c.get("regard_inscrit") is True and c.get("memes_ordres_que_ses_decisions") is True, "liste de contrôle non liée à ses décisions")
    return texte + f" ; regard n° {c.get('rang_du_regard')} sur la zone de contrôle"


def _relancer_causalite_controle(n: int, m: dict, racine: Path):
    """La liste de la zone de contrôle vient-elle bien du bot ? Le même générateur doit y redonner ses décisions."""
    from outils import causalite, scelle, stabilite
    motif = stabilite._motif(m["sha256_champion"], _sha(racine / m["controle"]))
    inscrits = [x for x in scelle.lire_registre().get("regards_controle") or [] if x.get("motif") == motif]
    _exiger(inscrits, "aucun regard inscrit pour cette liste de contrôle : la stabilité n'a pas pu la juger")
    _exiger(all(x.get("empreinte") == m["sha256_champion"] for x in inscrits), "le regard inscrit pour cette liste de contrôle ne porte pas l'empreinte du champion")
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


COMPTES_DE_L_ETAPE, COMPTE_GENERAL = ("essais", "n_reglages_essayes"), "n_essais"


def _nombre_annonce(v) -> int:
    """Un compte d'essais écrit par un rapport. Illisible (texte, vrai ou faux, vide, négatif, à virgule, non fini) : refus, jamais zéro."""
    if isinstance(v, list):
        return len(v)
    _exiger(_nombre(v) and v >= 0 and v == int(v), f"compte d'essais illisible : {v!r} (un nombre entier est attendu)"[:200])
    return int(v)


def _comptes(x, dessus: bool = True):
    """Les comptes d'essais d'un rapport, à tous les niveaux : (clé, nombre, « au premier niveau »). Dans un résultat de
    outils/causalite.py (reconnu à « n_coupes »), « essais » compte des coupes du marché, ici et dans son « controle_inverse » :
    ce ne sont pas des réglages essayés."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "controle_inverse" and "n_coupes" in x and isinstance(v, dict) and set(v) == {"changements", "essais"}:
                continue
            if k in (*COMPTES_DE_L_ETAPE, COMPTE_GENERAL) and not isinstance(v, dict) and not (k == "essais" and "n_coupes" in x):
                yield k, _nombre_annonce(v), dessus
            yield from _comptes(v, False)
    elif isinstance(x, list):
        for v in x:
            yield from _comptes(v, False)


def _essais_annonces(d: Path) -> tuple[dict[str, int], dict[str, int], int]:
    """Essais annoncés par les rapports de l'étape : ({rapport : compte du premier niveau}, {rapport : total de ses niveaux
    profonds}, plus grand `n_essais`). Un rapport qui en résume d'autres redonne leurs comptes en profondeur : ils ne s'ajoutent
    donc pas d'un rapport à l'autre. Un même contenu ne compte qu'une fois."""
    vus, annonces, profonds, general = set(), {}, {}, 0
    for f in sorted(d.rglob("*.json")) if d.is_dir() else []:
        sha, nom = _sha(f), f.relative_to(d).as_posix()
        if sha in vus:
            continue
        vus.add(sha)
        try:
            for cle, n, dessus in _comptes(_json(f)):
                if cle == COMPTE_GENERAL:
                    general = max(general, n)
                elif n:
                    ici = annonces if dessus else profonds
                    ici[nom] = max(ici.get(nom, 0), n) if dessus else ici.get(nom, 0) + n
        except Refus as e:
            raise Refus(f"{nom} : {e}") from None
    return annonces, profonds, general


def _essais_du_tour(t: dict, n: int, racine: Path) -> str | None:
    """Ce qui manque au compte d'essais d'un tour jugé (D110) : son rapport dit combien de variantes il a essayées (« essais » ou
    « n_reglages_essayes », au premier niveau ; sinon la somme de ceux de ses bancs), et le compteur les porte sous ce tour."""
    from outils import essais
    f = _fichier(t.get("rapport"), racine)
    comptes = [(x, dessus) for k, x, dessus in _comptes(_json(f)) if k in COMPTES_DE_L_ETAPE] if f else []
    haut, profonds = [x for x, dessus in comptes if dessus], [x for x, dessus in comptes if not dessus]
    dits = max(max(haut) if haut else sum(profonds), max(profonds, default=0)) if comptes else 0
    if dits < 1:
        return f"tour {t['id']} : son rapport ne dit pas combien de variantes il a essayées"
    inscrits = essais.compte(n, tour=t["id"])["n_essais"]
    return None if inscrits >= dits else f"tour {t['id']} : {dits} variantes dites par son rapport, {inscrits} au compteur sous ce tour"


def _essais_inscrits(n: int, d: Path, racine: Path):
    from outils import essais
    muets = [x for x in (_essais_du_tour(t, n, racine) for t in _tours_a_juger(n)) if x]
    sans = [t["id"] for t in _tours(n) if t.get("verdict") and essais.compte(n, tour=t["id"])["n_essais"] < 1]
    (annonces, profonds, general), compte, tout = _essais_annonces(d), essais.compte(n)["n_essais"], int(boucle.compte_essais()["n_essais"])
    total = sum(annonces.values())
    trop = [f"{k} ({x})" for k, x in profonds.items() if x > compte] + ([f"n_essais = {general} dans un rapport, {tout} au compteur toutes étapes comprises"] if general > tout else [])
    return not sans and total <= compte and not trop and not muets, ((" ; ".join(muets[:3]) + " ; " if muets else "") +
        f"{compte} essais au compteur pour l'étape {n}, {total} annoncés par {len(annonces)} rapports ; comptes plus grands que le compteur : {trop[:4] or 'aucun'} ; "
        f"tours fermés sans aucun essai inscrit : {sans or 'aucun'}")


# ------------------------------------------------------------------ étapes 2 à 8 : les pièces propres
def _positifs(lignes: list[dict], *cles) -> bool:
    return bool(lignes) and all(_nombre(x.get(k)) and x[k] >= 0 for x in lignes for k in cles)


def _erreurs_de_calibration(t: list[dict]) -> tuple[float, float]:
    """Erreur au carré des probabilités annoncées, et celle d'une IA muette qui annoncerait partout le taux moyen. Comparer les
    deux revient à comparer leurs scores de Brier : aucun seuil à choisir."""
    n = sum(x["n"] for x in t)
    moyenne = sum(x["n"] * x["part_gagnante"] for x in t) / n
    return (sum(x["n"] * (x["probabilite_annoncee"] - x["part_gagnante"]) ** 2 for x in t) / n,
            sum(x["n"] * (moyenne - x["part_gagnante"]) ** 2 for x in t) / n)


def _calibration(j: dict, _n_ordres: int) -> str:
    t = _liste(j.get("tranches"))
    _exiger(len(t) >= 5 and _positifs(t, "probabilite_annoncee", "part_gagnante", "n"), "« tranches » : au moins 5 {probabilite_annoncee, part_gagnante, n}")
    _exiger(all(x["probabilite_annoncee"] <= 1 and x["part_gagnante"] <= 1 for x in t) and sum(x["n"] for x in t) > 0, "tranches : probabilités au-dessus de 1, ou vides")
    juste, muette = _erreurs_de_calibration(t)
    _exiger(juste < muette, f"probabilités fausses : elles se trompent plus ({juste:.4f}) que le taux moyen de réussite annoncé partout ({muette:.4f})")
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
    _exiger(refaite or _raison(j.get("non_relancee")), f"{nom} : ni refaite par « relances », ni raison écrite avec des mots (non_relancee)")
    return controle(j, len(score.lire_table(racine / m["champion"]))) + (" ; refaite à la relance" if refaite else f" ; pas refaite : {j['non_relancee']}")


def _refaire_l_indice(x: dict, periodes: dict, racine: Path) -> dict:
    """Une ligne du classement, notée de nouveau : {protocole : {"score", "gagnants", "trades"}} pour chaque liste annoncée."""
    nom, notes = x.get("indice"), {}
    for p in ("long", "court"):
        rel = x.get(f"table_{p}")
        if rel is None and x.get(f"score_{p}") is None and x.get(f"verdict_{p}") is None:
            continue
        _exiger(_existe(rel, racine) and _sha(racine / rel) == x.get(f"sha256_table_{p}"), f"{nom} : liste d'ordres du classement ({p}) absente ou changée")
        sc = _noter(racine / rel, periodes.get(p), nom)
        bon = sc.get("verdict") == "OK" and _nombre(sc.get("score"))
        _exiger(_proche(sc.get("score"), x.get(f"score_{p}")) if bon else x.get(f"verdict_{p}") == sc.get("verdict"),
                f"{nom} ({p}) : score refait {sc.get('score')} ({sc.get('verdict')}), annoncé {x.get(f'score_{p}')} ({x.get(f'verdict_{p}')})")
        notes[p] = {"score": sc["score"] if bon else None, "gagnants": sc.get("gagnants_par_jour") or 0.0, "trades": sc.get("n_trades") or 0}
    _exiger(notes, f"{nom} : aucune liste d'ordres, donc aucun score à refaire")
    return notes


def _ordre_des_indices(lignes: list[dict], notes: dict[str, dict]) -> list[str]:
    """La règle du classement (décision D052), refaite avec les scores refaits : les indices à long historique entre eux ; un indice
    à historique court se range derrière le dernier indice long qu'il ne bat pas sur la période courte commune."""
    def cle(x: dict, p: str) -> tuple:
        n, cout = notes[x["indice"]].get(p) or {"score": None, "gagnants": 0.0}, x.get("cout_sur_sigma")
        return (math.inf if n["score"] is None else -n["score"], -n["gagnants"], cout if _nombre(cout) else math.inf)

    def valable(x: dict, p: str) -> bool:
        return cle(x, p)[0] < math.inf

    longs = sorted((x for x in lignes if "long" in notes[x["indice"]] and valable(x, "long")), key=lambda x: cle(x, "long"))
    courts = sorted((x for x in lignes if "long" not in notes[x["indice"]] and valable(x, "court")), key=lambda x: cle(x, "court"))
    places = [max([i + 1 for i, y in enumerate(longs) if not (valable(y, "court") and cle(x, "court") < cle(y, "court"))], default=0) for x in courts]
    ordre = [x["indice"] for i in range(len(longs) + 1) for x in [*(c for c, p in zip(courts, places) if p == i), *longs[i:i + 1]]]
    return ordre + [x["indice"] for x in lignes if x["indice"] not in ordre]


def _peut_etre_premier(x: dict, notes: dict) -> bool:
    """Un indice sans score, sans aucun trade, ou trop cher pour le capital (mesure du laboratoire) garde son rang sans jouer."""
    n = notes.get("long") or notes["court"]
    return n["score"] is not None and n["trades"] > 0 and not (isinstance(x.get("capital"), dict) and x["capital"].get("exclu"))


def _classement(d: Path, m: dict, racine: Path):
    """Étape 2 : les 14 indices, « sans données » seulement si l'étape 1 l'a constaté ; chaque score refait ; le premier et le
    challenger sont les deux meilleurs."""
    from labo import horaires
    j = _dict(d / "classement.json")
    _exiger(j.get("empreinte_juges") == empreintes.empreinte_globale(racine) and j.get("complet") is True, "classement.json absent, incomplet, ou fait avec d'autres juges")
    lignes = _liste(j.get("classement"))
    rangs = {x.get("indice"): x for x in lignes}
    _exiger(len(rangs) == len(lignes), "classement : un indice y est deux fois")
    constates = set(_dict(racine / "rapports" / "etape1" / "qualite_donnees.json").get("indices_sans_donnees") or {})
    absents = [i for i in INDICES_FUSION if i not in rangs and i not in constates]
    _exiger(not absents, f"indices ni classés, ni constatés sans données par l'étape 1 : {absents}")
    premier, second = j.get("premier"), j.get("challenger")
    _exiger(premier in rangs and second in rangs and premier != second, f"premier {premier!r} et challenger {second!r} doivent être deux indices classés")
    _exiger(horaires.nom_fusion(m["symbole"]) == premier, f"le champion joue {m['symbole']}, le premier du classement est {premier}")
    notes = {i: _refaire_l_indice(x, j.get("periodes") or {}, racine) for i, x in rangs.items()}
    courts = [i for i, x in notes.items() if "long" not in x]
    muets = [i for i, x in notes.items() if "court" not in x] if courts else []
    _exiger(not muets, f"{', '.join(courts)} n'ont que le protocole court : il faut la liste d'ordres du même protocole pour tous les indices ; absente : {muets}")
    ordre = [i for i in _ordre_des_indices(lignes, notes) if _peut_etre_premier(rangs[i], notes[i])]
    _exiger(ordre[:2] == [premier, second], f"scores refaits : les deux meilleurs sont {ordre[:2]}, annoncés {premier} et {second}")
    exclus = sorted(set(rangs) - set(ordre))
    return (f"{len(rangs)} indices classés, tous les scores refaits, sans données : {sorted(constates)} ; premier {premier}, challenger {second} ; "
            f"classés mais ne pouvant pas être joués (sans score, sans trade ou capital trop petit) : {exclus or 'aucun'}")


def _tour_cite(j: dict, n: int) -> dict:
    """Le tour jugé que cite une pièce : une comparaison ne vaut que par le journal des boucles et le compteur du juge."""
    t = next((t for t in _tours(n) if t["id"] == j.get("tour") and _juge(t)), None)
    _exiger(t, f"« tour » : {j.get('tour')!r} n'est pas un tour jugé de l'étape {n}")
    _comparaison_inscrite(t)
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
    _exiger(t.get("indice") == attendu, f"tour {t['id']} : jugé sur {t.get('indice')}, pas sur le challenger {attendu}")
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


# étape : [(nom de la ligne, contrôle(dossier, racine, fiche))] ; `fiche()` rend la fiche du champion, ou la refuse
PIECES_PROPRES = {
    2: [("Pièce : classement de tous les indices", lambda d, racine, fiche: _classement(d, fiche(), racine))],
    3: [("Pièce : recherche des sources (synthèse lue)", lambda d, racine, fiche: (_existe("docs/recherche/SYNTHESE.md", racine), "docs/recherche/SYNTHESE.md"))],
    4: [("Pièce : l'IA bat nettement le même bot sans IA", lambda d, racine, fiche: _ia_contre_sans_ia(d, fiche())),
        ("Pièce : étude des trades et des journées perdants", lambda d, racine, fiche: _erreurs_etudiees(fiche(), racine))],
    8: [("Pièce : journal des tours globaux", lambda d, racine, fiche: (_existe("docs/TOURS.md", racine), "docs/TOURS.md")),
        ("Pièce : le challenger de l'étape 2 a repassé l'épreuve", lambda d, racine, fiche: _challenger(d, fiche(), racine))]}


def _pieces_etape(n: int, d: Path, racine: Path, fiche) -> list[dict]:
    return [_juger("Pièce : " + nom, lambda f=f, c=c: _piece(n, f, c, fiche(), racine)) for nom, f, c in PIECES.get(n, [])] \
        + [_juger(nom, lambda f=f: f(d, racine, fiche)) for nom, f in PIECES_PROPRES.get(n, [])]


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


LIGNE_DU_TEMOIN, LIGNE_DU_CLASSEMENT = "Pièce : le champion bat les deux témoins au hasard", "Pièce : classement de tous les indices"
# lignes des juges lourds : (nom, négociable) ; la relecture par liens ne les refait pas, elle les cherche dans porte_<n>.json
LIGNES_DU_BOT = (("Fiche du champion (champion.json)", False), (LIGNE_DU_TEMOIN, True),
                 ("Pièce : le champion ne lit pas le futur", False), ("Pièce : la configuration pilote le bot, et chaque voisin sort du même bot", False),
                 ("Pièce : le champion tient quand ses ordres sont rejoués au tick", False), ("4. Stabilité", True),
                 ("La liste de la zone de contrôle vient du bot", False), ("5. Reproductibilité", False))


def noms_des_lignes_lourdes(n: int) -> list[str]:
    """Lignes d'une étape d'optimisation que seule la porte entière calcule."""
    if n not in ETAPES_OPTIMISATION:
        return []
    return [x[0] for x in LIGNES_DU_BOT] + ["Pièce : " + x[0] for x in PIECES.get(n, [])] + [x[0] for x in PIECES_PROPRES.get(n, [])]


def criteres_optimisation(n: int, racine: Path = RACINE, liens: bool = False) -> list[dict]:
    """Les lignes d'une étape 2 à 8. `liens` : sans relancer les juges qui lisent le marché (chaîne des portes, livraison)."""
    d = racine / "rapports" / f"etape{n}"
    fiche = _une_fois(lambda: _fiche(n, racine))
    # en mode « liens », la fiche est seulement lue : ses fichiers et son générateur ont pu bouger depuis
    m = _une_fois(lambda: _dict(d / "champion.json") if liens else fiche())
    champion = _une_fois(lambda: _champion_recalcule(n, m(), racine))
    L = [_juger("0. Porte précédente franchie avec les juges actuels", lambda: _porte_precedente(n, racine), False),
         _juger("1. Alternatives", lambda: _alternatives(n, racine)), _ligne_plateau(n, racine),
         _juger("3. Défi", lambda: _defi(n, d, racine), False),
         _juger("Champion lié à son tour et score refait", lambda: champion()[1], False),
         _juger("Comparaison du tour couronné refaite", lambda: _comparaison_refaite(n), False),
         _juger("Périodes jugées : les fenêtres fixées d'avance", lambda: _fenetres_jugees(n, m(), d, racine), False),
         _juger("Indice et levier du champion, des tours jugés et de leurs rapports", lambda: _indices_et_leviers(n, m(), d), False),
         _juger("6. Juges intacts", lambda: _juges_intacts(racine), False),
         _juger("7. Correction du nombre d'essais", lambda: _correction_des_essais(n, champion()[0])),
         _juger("Essais de l'étape tous inscrits au compteur", lambda: _essais_inscrits(n, d, racine), False)]
    if liens:
        return L

    def lie() -> dict:                                               # rien ne se relance sur un champion que le journal ne connaît pas
        champion()
        return m()

    controles = (lambda: f"complète, commit {fiche()['commit'][:8]}", lambda: _relancer_temoin(n, lie(), d, racine), lambda: _relancer_causalite(lie(), d, racine),
                 lambda: _relancer_reglages(lie(), racine), lambda: _relancer_rejeu(lie(), d, racine), lambda: _relancer_stabilite(n, lie(), d, racine),
                 lambda: _relancer_causalite_controle(n, lie(), racine), lambda: _relancer_reproduction(n, lie(), d, racine))
    return L + [_ligne_temoin(nom, f) if nom == LIGNE_DU_TEMOIN else _juger(nom, f, negociable) for (nom, negociable), f in zip(LIGNES_DU_BOT, controles)] + _pieces_etape(n, d, racine, fiche)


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
    familles, declarees, preuves = _familles(juges, n, racine)[0], j.get("lignes"), j.get("preuves")
    indices = sorted({t["indice"] for t in juges if t.get("indice")})          # écrits par la machine à l'ouverture des tours
    au_hasard, noms = any(x["ligne"] == LIGNE_DU_TEMOIN for x in fausses), [x["ligne"] for x in fausses]
    if au_hasard and n == boucle.PREMIERE_ETAPE_NOTEE and LIGNE_DU_CLASSEMENT in noms:
        return None                                                            # le classement y prouve qu'un autre indice a été essayé
    if au_hasard and n > boucle.PREMIERE_ETAPE_NOTEE and (len(indices) < LIMITE_INDICES or not (_couronnes(n) and _couronnes(n)[-1].get("indice") in indices)):
        return None                                                            # §2 : « change de famille d'idées, puis d'indice »
    rapports = {t.get("rapport") for t in juges}
    ok = len(juges) >= LIMITE_TOURS and len(familles) >= LIMITE_FAMILLES and isinstance(declarees, list) \
        and all(x["ligne"] in declarees for x in fausses) and _raison(j.get("explication"), 80) \
        and isinstance(preuves, list) and bool(preuves) and all(_existe(p, racine) and p in rapports for p in preuves)
    return {"lignes": [x["ligne"] for x in fausses], "explication": j["explication"], "preuves": preuves,
            "tours": len(juges), "familles": len(familles), "indices": indices} if ok else None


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


def _defauts_du_symbole(sym: str, s: dict, racine: Path, debut_scelle: str, debut_controle: str) -> list[str]:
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
    recherche = len([m for m in libres if m < debut_controle[:7]])     # seuls ces mois donnent leurs prix (un rapport d'avant cette règle en compte plus)
    d += [] if h["mois_a_mesurer"] == recherche and h["mois_mesures"] <= recherche else [f"test d'heure fait sur {h['mois_mesures']} mois, la recherche en a {recherche}"]
    d += [] if h["mois_mesures"] >= 0.8 * recherche else ["test d'heure mesurable sur trop peu de mois"]
    d += [] if 0 < s["ticks_gardes"] <= s["ticks_bruts"] and s["hors_ordre"] <= 1e-6 * s["ticks_bruts"] else ["ticks absents ou hors ordre"]
    trous = s["minutes_de_trous_inattendus"] / s["minutes_attendues"]
    d += [] if trous <= q.PART_TROUS_MAX and abs(trous - s["part_de_trous_inattendus"]) < 1e-4 else ["trop de trous, ou part des trous fausse"]
    return [f"{sym} : {x}" for x in d]


def _qualite(d: Path, racine: Path):
    """Le verdict de qualite_donnees.json est refait à partir de ses chiffres : un mot « OK » ne suffit pas. Un rapport fait avec
    d'autres juges est refusé."""
    from labo import couts
    from outils import scelle
    q, conf = _dict(d / "qualite_donnees.json"), couts.config()["symboles"]
    syms = q.get("symboles")
    _exiger(isinstance(syms, dict) and syms, "qualite_donnees.json absent ou sans indices")
    defauts = [] if q.get("empreinte_juges") == empreintes.empreinte_globale(racine) else ["rapport fait avec d'autres juges (empreinte_juges) : relancer outils/qualite_donnees.py"]
    defauts += [f"{x} : pas contrôlé" for x in conf if x not in syms]
    for sym, s in syms.items():
        try:
            defauts += _defauts_du_symbole(sym, s, racine, str(scelle.date_debut("scelle")), str(scelle.date_debut("controle")))
        except (KeyError, TypeError, ValueError, ZeroDivisionError, AttributeError) as e:
            defauts.append(f"{sym} : contrôle incomplet ({type(e).__name__} : {e})")
    sans = q.get("indices_sans_donnees") or {}
    attendus = sorted(set(INDICES_FUSION) - {conf[x].get("fusion") for x in syms if x in conf})
    defauts += [] if sorted(sans) == attendus and all(_raison(x, 20) for x in sans.values()) else [f"indices sans données : {sorted(sans)}, attendus avec leur raison : {attendus}"]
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
    if t["table_sha256"] == t["table_moteur_sha256"]:
        return ["testeur officiel : la liste du testeur est le fichier du moteur, recopié"]
    a, b = score.lire_table(racine / t["table"]), score.lire_table(racine / t["table_moteur"])
    faux = verdict_final.defauts_du_rapport((racine / t["rapport"]).read_bytes(), a)
    d += [f"testeur officiel : {faux}"] if faux else []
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
        defauts += [] if _raison(m.get("raison")) and _tentatives_refusees(m, racine) >= 3 else ["raison écrite, ou trois refus « sans compte » prouvés par leur journal, absents"]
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
    sans_preuve = [x.get("id") for x in rem if not (_existe(x.get("preuve"), racine) or _raison(x.get("preuve"), 20))]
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


def _fichiers_compiles(texte: str) -> set[str]:
    """Noms exacts des sources compilées, lus sur les lignes « compiling » du journal (« VieuxScalpIA.mq5 » n'est pas « ScalpIA.mq5 »)."""
    return {x.strip() for ligne in texte.splitlines() if "compiling" in ligne for x in re.findall(r"([^\\/:*?\"<>|]+\.mq5)", ligne)}


def _compilation(d: Path, racine: Path):
    c = _dict(d / "compilation.json")
    faux = [k for k, f in (("sha256_mq5", "ScalpIA.mq5"), ("sha256_ex5", "ScalpIA.ex5")) if not _existe(f"mt5/{f}", racine) or c.get(k) != _sha(racine / "mt5" / f)]
    _exiger(not faux, f"compilation.json absent, ou {', '.join(faux)} ne sont pas les empreintes des fichiers de mt5/")
    journal = _fichier(c.get("journal"), racine)
    _exiger(journal and c.get("sha256_journal") == _sha(journal), "journal de compilation absent, ou sha256_journal faux")
    texte = _texte_mt5(journal.read_bytes())
    resultats, compiles = re.findall(r"(\d+) errors?, (\d+) warnings?", texte), _fichiers_compiles(texte)
    _exiger(compiles == {"ScalpIA.mq5"}, f"le journal doit être celui de la compilation de ScalpIA.mq5, et d'elle seule : {sorted(compiles) or 'aucun fichier compilé'}")
    _exiger(resultats == [("0", "0")], f"le journal ne dit pas une seule fois « 0 errors, 0 warnings » : {resultats or 'aucun résultat'}")
    return c.get("erreurs") == 0 and c.get("avertissements") == 0, f"erreurs {c.get('erreurs')}, avertissements {c.get('avertissements')}, journal {c['journal']} relu"


def epreuve_antibug(nom: str, e: dict, racine: Path = RACINE):
    """Une épreuve anti-bug : réussie avec sa preuve, ou laissée au propriétaire si elle demande vraiment son compte.

    La preuve est un texte de rapports/etape9/ propre à cette épreuve : il porte son nom et les 12 premiers caractères de
    l'empreinte du .ex5 essayé."""
    toutes = _liste(e.get("epreuves"))
    noms = [x.get("nom") for x in toutes]
    _exiger(sorted(map(str, noms)) == sorted(EPREUVES_ANTIBUG), "epreuves.json : chaque épreuve y est une fois, et une seule, sans autre nom")
    x = toutes[noms.index(nom)]
    _exiger(_sha(racine / "mt5" / "ScalpIA.ex5") is not None and e.get("sha256_ex5") == _sha(racine / "mt5" / "ScalpIA.ex5"), "épreuves absentes, ou faites avec un autre .ex5")
    if x.get("resultat") == PROPRIETAIRE:
        _exiger(nom in EPREUVES_DU_PROPRIETAIRE, "cette épreuve se fait sans compte : elle ne peut pas être laissée au propriétaire")
        _exiger(_raison(x.get("raison")), f"raison écrite trop courte ou vide de sens (au moins {RAISON_MIN} caractères et {MOTS_MIN} mots différents)")
        return True, f"{PROPRIETAIRE} : {x['raison']}", f"à faire par le propriétaire : {x['raison']}"
    f = _fichier(x.get("preuve"), racine)
    _exiger(x.get("resultat") == REUSSI and f, f"{x.get('resultat')} ; preuve : {x.get('preuve')}")
    texte = f.read_bytes().decode("utf-8", "replace")
    _exiger(f.resolve().is_relative_to((racine / "rapports" / "etape9").resolve()) and nom in texte and e["sha256_ex5"][:12] in texte,
            f"preuve {x['preuve']} : attendu, un texte de rapports/etape9/ qui porte le nom de l'épreuve et {e['sha256_ex5'][:12]} (le .ex5 essayé)")
    _exiger(sum(y.get("preuve") == x["preuve"] for y in toutes) == 1, f"preuve {x['preuve']} donnée pour plusieurs épreuves")
    return True, f"{REUSSI} ; preuve : {x['preuve']}"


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
    calcul = {"pieces": vj.get("pieces"), "lignes_fausses": vj.get("lignes_manquantes")}
    _exiger(reg.get("jugement") == calcul, "les pièces ou les lignes fausses du verdict ne sont pas celles du premier calcul, inscrit au registre")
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
    # relue par ses liens, la porte garde les lignes lourdes que la « limite atteinte » avait excusées : la limite est prouvée de nouveau
    vues = {x["ligne"] for x in lignes}
    lourdes = [x for x in _liste(_porte_enregistree(n, racine).get("lignes")) if x.get("ok") is not True and x.get("ligne") not in vues
               and x.get("ligne") in noms_des_lignes_lourdes(n)] if liens else []
    tout = all(x["ok"] for x in lignes) and not lourdes
    limite = None if tout or n not in ETAPES_OPTIMISATION else limite_atteinte(n, [*lignes, *({"negociable": False, **x, "ok": False} for x in lourdes)], racine)
    for x in lignes:
        if limite and x["ligne"] in limite["lignes"]:
            x["mention"] = f"étape {n} passée par « limite atteinte », ligne excusée : {x['ligne']}" + (f" ; {x['mention']}" if x.get("mention") else "")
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
        print("PORTE FRANCHIE PAR « LIMITE ATTEINTE ». Lignes excusées, à citer en tête de VERDICT.md :")
        for x in res["limite_atteinte"]["lignes"]:
            print("  [EXCUSÉE] " + x)
        print("  " + res["limite_atteinte"]["explication"])
    else:
        print("PORTE FERMÉE.")
    ecrit = None if a.sans_enregistrer else _enregistrer(res)
    if ecrit:
        print(ecrit)
    return 0 if res["franchie"] else 1


if __name__ == "__main__":
    sys.exit(main())
