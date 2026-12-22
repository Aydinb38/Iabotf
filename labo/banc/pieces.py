"""Pièces d'un champion du banc : tout ce que les juges de la porte demandent, fabriqué en une commande.

    python3 -m labo.banc.pieces USTEC --variante NOM --protocole long [--seulement ETAPE ...] [--apprentissage [--pause-apres S]] [--fils 1]
    python3 -m labo.banc.pieces USTEC --variante NOM --protocole essai --bac-a-sable DOSSIER          (répétition)

Le banc et la liste officielle de la variante doivent exister (labo/banc/etape2.py ; dans un bac à sable, l'étape « banc » les fait).
Chaque étape tourne dans son propre programme (le juge de causalité se recopie lui-même : il ne doit pas hériter de fils
d'exécution) et laisse sa pièce dans rapports/etape2/bancs/<variante>/pieces/<SYM>_<protocole>/ :

    generateur     le module labo/banc/champions/etape2_<SYM>.py, puis l'égalité, mois par mois et au bit près, entre ce que rend le
                   générateur et les décisions de la liste officielle, et entre les deux listes d'ordres -> generateur.json
    voisins        la liste d'ordres de chaque réglage voisin (−10 % et +10 %, ou l'entier d'à côté) et l'entrée du juge de stabilité
                   -> stabilite_entree.json, config_champion.json, voisins/*.parquet. SANS la zone de contrôle : la liste de contrôle
                   se fait une seule fois, à la porte ; tant qu'elle manque, le juge répond « stable : faux »
    temoin         outils/temoin.py -> temoin.json
    causalite      outils/causalite.py -> causalite.json
    rejeu          outils/rejouer_ticks.py -> rejeu_ticks.json
    stabilite      outils/stabilite.py sur l'entrée ci-dessus, sans inscrire de regard -> stabilite_sans_controle.json
    relances       la commande qui refait la liste à partir de rien, au format de outils/reproduire.py -> relances.json
    reproduction   (bac à sable seulement) outils/reproduire.py dans une copie du projet -> reproductibilite.json

Avant chaque étape, le rapport du banc, ses décisions et sa recette doivent être ceux que le banc a écrits (empreintes SHA-256).

Code retour. 0 : toutes les pièces sont faites et chaque juge a pu juger, même si sa réponse est non (« ne bat pas le hasard ») ; ces
réponses sont nommées. 1 : une étape est EN PANNE, nommée avec sa raison : elle a planté, un juge a refusé l'entrée ou n'a pas reconnu
la liste ou les décisions, un juge n'a pas pu noter (liste rejetée ou trop courte, trop peu de coupes), le générateur ou la relance ne redonnent pas la liste (`panne`, aussi dans pieces.json). 5 : en pause.
Chaque étape écrit aussi sa durée et sa mémoire au plus haut, programmes lancés par le juge compris (`memoire_go`).

Les réglages voisins. Le champion est une marche en avant : son trade, sa sévérité et son modèle changent d'un pli à l'autre. Ses
réglages sont donc écrits en deux groupes dans config_champion.json :
  - ceux du jeu, sans réapprendre : `risque`, et des facteurs qui valent 1 chez le champion et multiplient, dans tous les plis,
    l'objectif, le stop, la durée et l'exigence (le seuil de note, s'il y a un modèle). La liste du voisin vient du générateur ;
  - ceux de l'apprentissage et du choix (`modele`, `selection`), avec --apprentissage : tout le banc est refait pour chaque voisin,
    sans rien inscrire au compteur (un voisin n'est jamais candidat : il ne sert qu'à juger le champion), avec le nombre de fils
    du banc jugé et non celui de la commande : un autre nombre de fils changerait aussi le modèle. C'est long (deux bancs entiers par
    réglage) : chaque voisin appris est gardé dans voisins_appris/ avec son empreinte, et une commande coupée puis relancée ne refait que
    ceux qui manquent. --pause-apres SECONDES s'arrête d'elle-même après le voisin en cours (code 5) : relancer la même commande.
Un réglage dont les deux voisins donnent exactement les gains du champion n'a pas d'effet : le juge demande de le retirer de la
configuration ; il est alors nommé dans pieces.json (`reglages_sans_effet`). Si un seul côté est sans effet, une valeur plus éloignée est
essayée de ce côté (15, 20 puis 25 %, le plus loin que le juge admette ; `valeurs_eloignees`). Si elle est encore sans effet, rien
n'est déclaré à la place du juge : il refuse ce voisin, et l'étape « stabilite » le dit. Un voisin qui ne passe plus aucun ordre reste
dans l'entrée ; quand il y en a deux, le juge refuse le second comme une copie du premier : c'est un non, pas une panne.
"""
from __future__ import annotations

import argparse
import copy
import datetime as _dt
import hashlib
import json
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo.banc import etape2, generateur, modele, zones  # noqa: E402
from outils import boucle, empreintes, essais, scelle, score  # noqa: E402

ETAPES = ("generateur", "voisins", "temoin", "causalite", "rejeu", "stabilite", "relances")
PAUSE = 5                                            # code retour d'une étape qui s'est arrêtée d'elle-même
REPETITION = ("banc", *ETAPES, "reproduction")
ELAN_CIVIL = 38                                      # jours civils avant chaque mois : au moins l'élan du générateur
SUITE = 5
FACTEURS_DU_JEU = ("objectif", "stop", "duree", "exigence")
SANS_CHIFFRE = {"lambda_l2": "penalite_des_feuilles"}          # le juge de stabilité refuse un chiffre dans un nom de réglage


def installer(bac: Path) -> None:
    """Rapports et journaux dans `bac` (même rangement que le projet) : rien n'est écrit dans les vrais."""
    bac = bac.resolve()
    if bac == RACINE or RACINE.is_relative_to(bac):
        raise ValueError("le bac à sable ne peut pas être le projet lui-même")
    etape2.RACINE, etape2.DOSSIER = bac, bac / "rapports" / "etape2"
    boucle.RACINE, boucle.DOSSIER = bac, bac / "rapports" / "boucles"
    boucle.JOURNAL, boucle.ETAT = boucle.DOSSIER / "journal.jsonl", boucle.DOSSIER / "etat.json"
    essais.JOURNAL = bac / "rapports" / "essais" / "journal.jsonl"
    registre = bac / "rapports" / "scelle" / "registre.json"
    if not registre.exists() and scelle.REGISTRE.exists():
        registre.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(scelle.REGISTRE, registre)
    scelle.REGISTRE = registre


class EnPause(Exception):
    """Le temps demandé est passé : ce qui est fait est gardé, la même commande continue."""


class Champion:
    """Les fichiers d'un champion et l'endroit de ses pièces."""

    def __init__(self, sym: str, protocole: str, v: dict, fils: int = 1, n_tirages: int = 200):
        self.sym, self.protocole, self.v, self.fils, self.n_tirages = sym, protocole, v, fils, n_tirages
        self.ch = etape2.chemins(v["nom"], sym, protocole)
        self.dossier = self.ch["rapport"].parent / "pieces" / f"{sym}_{protocole}"
        self.periode = etape2.periode_du_juge(sym, protocole)

    @property
    def dans_un_bac(self) -> bool:
        return etape2.RACINE != RACINE

    def module(self) -> tuple[str, Path]:
        """(nom donné au juge, dossier du module)."""
        if self.dans_un_bac:
            return f"etape2_{self.sym}_essai:decisions", etape2.RACINE / "champions"
        return f"labo.banc.champions.etape2_{self.sym}:decisions", RACINE / "labo" / "banc" / "champions"

    def fils_du_banc(self) -> int:
        """Fils d'exécution de l'apprentissage du banc jugé (`fils`, lui, ne sert qu'à l'étape « banc »)."""
        return int(etape2.rapport_a_jour(self.sym, self.protocole, self.v)["fils"])

    def ecrire(self, nom: str, res: dict) -> dict:
        etape2._ecrire(self.dossier / nom, res)
        return res

    def relatif(self, chemin: Path) -> str:
        return str(Path(chemin).resolve().relative_to(etape2.RACINE.resolve()))


# ------------------------------------------------------------------ le générateur sur toute la période
def listes_du_generateur(sym: str, periode: tuple[str, str], recette: Path, voisins: dict[str, dict], motif: str, modele_de_liste) -> dict:
    """{nom: (décisions, liste d'ordres)} du générateur sur toute la période, mois par mois, pour chaque jeu de facteurs.
    `modele_de_liste` : une liste d'ordres quelconque, dont une liste vide reprend les colonnes."""
    import pandas as pd
    from outils import rejouer_ticks
    f = generateur.pour(recette)
    morceaux = {nom: [] for nom in voisins}
    for bloc in rejouer_ticks._blocs(*zones.exiger_recherche(*periode)):
        a = (_dt.date.fromisoformat(bloc["iso_a"]) - _dt.timedelta(days=ELAN_CIVIL)).isoformat()
        m = zones.charger_marche(sym, a, rejouer_ticks._fin_de_bloc(bloc, periode[1], SUITE), motif, mois_absents="tolerer")
        d = generateur.lignes_du_marche(m, sym)
        for nom, facteurs in voisins.items():
            o, table = generateur.decider(m, f.recette, f.modeles, facteurs, d, avec_liste=True)
            if table is None:
                continue
            g = (o["t_dec"] >= bloc["d"]) & (o["t_dec"] < bloc["f"])
            morceaux[nom].append(({c: x[g] for c, x in o.items()}, table[g]))
        del m, d
    res = {}
    for nom, x in morceaux.items():
        if not x:                                                          # aucun réglage retenu dans aucun pli : liste vide, pas une panne
            res[nom] = (generateur._vide(), modele_de_liste.iloc[:0].copy())
            continue
        table = pd.concat([t for _, t in x], ignore_index=True)
        table["groupe"] = np.arange(len(table), dtype=np.int64)
        res[nom] = ({c: np.concatenate([o[c] for o, _ in x]) for c in generateur.COLONNES}, table)
    return res


def faire_banc(c: Champion) -> dict:
    if not c.dans_un_bac:
        raise ValueError("le banc du vrai champion se fait dans un tour de boucle (labo/banc/tour_etape2.py), pas ici")
    etape2.banc(c.sym, c.protocole, c.v, c.fils)
    off = etape2.officiel(c.sym, c.protocole, c.v)
    return {"ordres": off["moteur"]["ordres"], "verdict": off["score"]["verdict"], "raisons": off["score"].get("raisons") or [], "score": off["score"].get("score"), "moteur": off["moteur"]}


def faire_generateur(c: Champion) -> dict:
    nom, dossier = c.module()
    module = generateur.ecrire_module(c.ch["recette"], dossier, nom.partition(":")[0].rpartition(".")[2])
    dec, liste = dict(np.load(c.ch["decisions"])), score.lire_table(c.ch["table"])
    decisions, table = listes_du_generateur(c.sym, c.periode, c.ch["recette"], {"champion": {}}, "pièces : générateur du champion", liste)["champion"]
    ecarts = generateur.ecarts(decisions, dec)
    return c.ecrire("generateur.json", {"generateur": nom, "module": str(module), "decisions": int(decisions["t_dec"].shape[0]), "decisions_de_la_liste": int(len(liste)),
                                        "ecarts": ecarts, "memes_decisions_au_bit_pres": not ecarts,
                                        "meme_liste_d_ordres": score.empreinte_table(table) == score.empreinte_table(liste)})


# ------------------------------------------------------------------ réglages voisins
def config_du_champion(c: Champion, apprentissage: bool) -> dict:
    """Tous les réglages chiffrés du champion, sous des noms sans chiffre. Les grilles de la variante (trades, quantiles) y sont par le
    fichier de la variante : ce que le champion en a retenu est couvert par les facteurs."""
    v = c.v
    facteurs = {k: 1.0 for k in FACTEURS_DU_JEU if k != "exigence" or v["genre"] != "signaux"}
    variante = etape2.RACINE / "labo" / "banc" / "variantes" / f"{v['nom']}.json"
    if c.dans_un_bac:
        etape2._ecrire(variante, v)
    config = {"symbole": c.sym, "variante": c.relatif(variante), "recette": c.relatif(c.ch["recette"]), "genre": v["genre"].replace("_", " "),
              "risque": float(v["risque"]), "facteurs": facteurs}
    if apprentissage:
        config["selection"] = dict(v["selection"])
        if v["genre"] != "signaux":
            tout = {k: x for k, x in modele.PARAMS.items() if isinstance(x, (int, float)) and not isinstance(x, bool) and k != "verbose"}
            tout |= {"tours_max": modele.TOURS_MAX, "arret": modele.ARRET, "un_sur": modele.UN_SUR} | (v.get("modele") or {})
            config |= {"graine": int(tout.pop("seed")), "_constantes": ["graine"]}
            config["modele"] = {SANS_CHIFFRE.get(k, k): x for k, x in tout.items()}
    return config


def valeurs_voisines(x: float) -> tuple[float, float]:
    """Une valeur un peu plus basse et une un peu plus haute, au sens du juge (5 à 25 %, ou l'entier d'à côté)."""
    if isinstance(x, int):
        pas = max(1, round(0.1 * x))
        return x - pas, x + pas
    return round(0.9 * x, 12), round(1.1 * x, 12)


def valeurs_plus_loin(x: float, y: float) -> list[float]:
    """Les valeurs du même côté que y, plus éloignées, que le juge admet encore (25 % au plus), de la plus proche à la plus lointaine."""
    sens, faites = (1 if y > x else -1), []
    for part in (0.15, 0.20, 0.25):
        z = x + sens * int(part * abs(x)) if isinstance(x, int) else round(x + sens * part * abs(x), 12)
        if abs(z - x) > abs(y - x) and z not in faites:
            faites.append(z)
    return faites


def _voisins_du_jeu(c: Champion, valeurs: list[tuple]) -> list[dict]:
    """`valeurs` : (nom du réglage, valeur du champion, valeur voisine, étiquette)."""
    demandes, lignes = {}, []
    for nom, x, y, etiquette in valeurs:
        demandes[etiquette] = {nom.partition(".")[2] or nom: y / x}
        lignes.append({"parametre": nom, "valeur": y, "etiquette": etiquette})
    listes = listes_du_generateur(c.sym, c.periode, c.ch["recette"], demandes, "pièces : réglages voisins", score.lire_table(c.ch["table"]))
    return [x | {"liste": listes[x["etiquette"]][1]} for x in lignes]


def _voisin_appris(c: Champion, etiquette: str, v: dict, fils: int) -> tuple:
    """(liste d'ordres du voisin, vrai s'il vient d'être appris). Une liste gardée n'est relue que si elle a été faite avec les mêmes
    variante, code, juges, données et fils, et si son fichier n'a pas changé."""
    chemin = c.dossier / "voisins_appris" / f"{etiquette}.parquet"
    fiche, empreinte = etape2._lire(chemin.with_suffix(".json")) or {}, hashlib.sha256(f"{etape2.empreinte_essai(c.sym, c.protocole, v)}|{fils}".encode()).hexdigest()
    if fiche.get("empreinte") == empreinte and chemin.is_file() and etape2._sha256(chemin) == fiche["sha256"]:
        return score.lire_table(chemin), False
    with tempfile.TemporaryDirectory(prefix="scalpia_voisin_") as tmp:
        _, dec = etape2.calculer(c.sym, c.protocole, v, fils, Path(tmp))
    liste, _, _ = etape2.table_officielle(c.sym, dec, c.periode, "pièces : réglages voisins")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    liste.to_parquet(chemin, index=False)
    etape2._ecrire(chemin.with_suffix(".json"), {"empreinte": empreinte, "sha256": etape2._sha256(chemin), "ordres": len(liste)})
    return liste, True


def _voisins_de_l_apprentissage(c: Champion, valeurs: list[tuple], pause_apres: float | None = None) -> list[dict]:
    lignes, noms, fils = [], {y: x for x, y in SANS_CHIFFRE.items()}, c.fils_du_banc()
    t0, appris = time.time(), 0
    for nom, _, y, etiquette in valeurs:
        if pause_apres is not None and appris and time.time() - t0 >= pause_apres:
            raise EnPause(f"{len(lignes)} voisins de l'apprentissage gardés sur {len(valeurs)} : relancer la même commande")
        groupe, _, cle = nom.partition(".")
        v = copy.deepcopy(c.v)
        v.setdefault(groupe, {})[noms.get(cle, cle)] = y
        t1 = time.time()
        liste, neuf = _voisin_appris(c, etiquette, v, fils)
        appris += neuf
        lignes.append({"parametre": nom, "valeur": y, "etiquette": etiquette, "liste": liste})
        print(f"  voisin {nom} = {y} : {len(liste)} ordres" + (f" ({time.time() - t1:.0f} s)" if neuf else " (relu)"), flush=True)
    return lignes


def _a_essayer(config: dict, groupes: tuple[str, ...]) -> list[tuple]:
    res = []
    for groupe in groupes:
        x = config.get(groupe, {})
        for nom, y in x.items() if isinstance(x, dict) else [("", x)]:
            if not isinstance(y, str):
                res += [(f"{groupe}.{nom}" if nom else groupe, y, z, f"{nom or groupe}_{cote}") for z, cote in zip(valeurs_voisines(y), ("bas", "haut"))]
    return res


def faire_voisins(c: Champion, apprentissage: bool, pause_apres: float | None = None) -> dict:
    config = config_du_champion(c, apprentissage)
    du_jeu, appris = _a_essayer(config, ("facteurs", "risque")), _a_essayer(config, ("selection", "modele") if apprentissage else ())
    lignes = _voisins_de_l_apprentissage(c, appris, pause_apres)                             # d'abord : c'est ce qui se fait en plusieurs fois
    lignes = _voisins_du_jeu(c, du_jeu) + lignes
    levier = score.levier_du_compte(c.sym)

    def gains(table) -> np.ndarray:
        sc = score.calculer(table, c.periode, detail=True, levier_max=levier)
        return np.asarray(sc.get("_gains", []), dtype=np.float64)

    g0, sans_effet = gains(score.lire_table(c.ch["table"])), []

    def sans_changement(x: dict) -> bool:
        g = gains(x["liste"])
        return g.shape == g0.shape and np.allclose(g, g0, rtol=1e-9, atol=1e-15)

    pareil, eloignees = [x["etiquette"] for x in lignes if sans_changement(x)], {}
    for x, (nom, du_champion, y, etiquette) in zip(lignes, du_jeu + appris):
        if etiquette not in pareil or all(z["etiquette"] in pareil for z in lignes if z["parametre"] == nom):
            continue
        for y in valeurs_plus_loin(du_champion, y):                        # un seul côté sans effet : plus loin de ce côté
            plus = [(nom, du_champion, y, f"{etiquette}_{y:g}")]
            r = (_voisins_de_l_apprentissage if (nom, du_champion) in {z[:2] for z in appris} else _voisins_du_jeu)(c, plus)[0]
            if not sans_changement(r):
                x |= r | {"etiquette": etiquette}
                pareil.remove(etiquette)
                eloignees[nom] = y
                break
    for nom in dict.fromkeys(x["parametre"] for x in lignes):
        if all(x["etiquette"] in pareil for x in lignes if x["parametre"] == nom):
            groupe, _, cle = nom.partition(".")
            sans_effet.append(nom)
            del (config[groupe] if cle else config)[cle or groupe]
    dossier = c.dossier / "voisins"
    shutil.rmtree(dossier, ignore_errors=True)
    dossier.mkdir(parents=True)
    entree = {"periode": list(c.periode), "champion": c.relatif(c.ch["table"]), "symbole": c.sym, "config_champion": c.relatif(c.dossier / "config_champion.json"), "voisins": []}
    for x in lignes:
        if x["parametre"] in sans_effet:
            continue
        chemin = dossier / f"{x['etiquette']}.parquet"
        x["liste"].to_parquet(chemin, index=False)
        entree["voisins"].append({"parametre": x["parametre"], "valeur": x["valeur"], "table": c.relatif(chemin)})
    c.ecrire("config_champion.json", {k: x for k, x in config.items() if x != {}})
    c.ecrire("stabilite_entree.json", entree)
    return {"voisins": len(entree["voisins"]), "reglages_sans_effet": sans_effet, "voisins_identiques_au_champion": [x for x in pareil if x.rpartition("_")[0] not in {y.rpartition(".")[2] for y in sans_effet}],
            "valeurs_eloignees": eloignees, "voisins_sans_ordre": [f"{x['parametre']}={x['valeur']:g}" for x in lignes if not len(x["liste"])],
            "avec_apprentissage": apprentissage, "manque": ["controle", "decisions_controle"]}


# ------------------------------------------------------------------ juges
def faire_temoin(c: Champion) -> dict:
    from outils import temoin
    comptees = max(int(essais.compte(etape2.ETAPE)["n_essais"]), int(essais.nombre_variantes(etape2.ETAPE)))      # comme la commande du juge
    r = temoin.juger_fichiers(c.sym, c.periode, c.ch["decisions"], c.ch["table"], c.n_tirages, n_variantes=max(1, comptees))
    return c.ecrire("temoin.json", r | {"etape": etape2.ETAPE, "essais_comptes_a_l_etape": comptees, "empreinte_juges": empreintes.empreinte_globale()})


def faire_causalite(c: Champion) -> dict:
    from outils import causalite
    nom, dossier = c.module()
    generateur.ecrire_module(c.ch["recette"], dossier, nom.partition(":")[0].rpartition(".")[2])       # celui de cette variante, pas d'une autre
    if c.dans_un_bac:
        sys.path.insert(0, str(dossier))
    r = causalite.juger_fichiers(nom, c.sym, c.periode, c.ch["decisions"], c.ch["table"])
    return c.ecrire("causalite.json", r | {"etape": etape2.ETAPE, "empreinte_juges": empreintes.empreinte_globale()})


def faire_rejeu(c: Champion) -> dict:
    from outils import rejouer_ticks
    r, table = rejouer_ticks.juger_fichiers(c.sym, c.periode, c.ch["decisions"], c.ch["table"])
    c.ecrire("rejeu_ticks.json", r | {"etape": etape2.ETAPE, "empreinte_juges": empreintes.empreinte_globale()})
    if len(table):
        table.to_parquet(c.dossier / "liste_au_tick.parquet", index=False)
    return r


def faire_stabilite(c: Champion) -> dict:
    """Périodes et voisins seulement : sans liste de contrôle, le juge s'arrête avant tout regard sur cette zone."""
    from outils import stabilite
    entree = json.loads((c.dossier / "stabilite_entree.json").read_text(encoding="utf-8"))
    if "controle" in entree or "decisions_controle" in entree:
        raise ValueError("cette étape ne juge jamais la zone de contrôle : c'est le travail de la porte")
    r = stabilite.juger(entree, etape2.ETAPE, noter_regard=False, racine=etape2.RACINE)
    vides = [f"{x['parametre']}={x['valeur']:g}" for x in entree["voisins"] if not len(score.lire_table(etape2.RACINE / x["table"]))]
    return c.ecrire("stabilite_sans_controle.json", r | {"voisins_sans_ordre": vides})


def faire_relances(c: Champion) -> dict:
    commande = (f"python3 -m labo.banc.etape2 officiel {c.sym} --variante {c.v['nom']} --protocole {c.protocole} "
                f"--fils {c.fils_du_banc()} --sortie {{sortie}}")
    return c.ecrire("relances.json", {"description": f"{c.sym}, variante {c.v['nom']}, protocole {c.protocole} : lecture du jeu de données, apprentissage, choix de "
                                                     "chaque pli et moteur, à partir de rien",
                                      "relances": [{"commande": commande, "enregistre": c.relatif(c.ch["table"])}]})


def faire_reproduction(c: Champion) -> dict:
    """outils/reproduire.py dans une COPIE du projet (il déplace des fichiers pendant la relance) ; les données y sont des liens."""
    if not c.dans_un_bac:
        raise ValueError("pour le vrai champion : python3 outils/reproduire.py --etape 2, à la porte, sans rien d'autre qui travaille dans le projet")
    copie = etape2.RACINE / "copie_du_projet"
    shutil.rmtree(copie, ignore_errors=True)
    copie.mkdir()
    for nom in ("labo", "outils", "docs"):
        shutil.copytree(RACINE / nom, copie / nom, ignore=shutil.ignore_patterns("__pycache__"))
    (copie / "donnees").mkdir()
    for x in (RACINE / "donnees").iterdir():
        if x.is_dir():
            (copie / "donnees" / x.name).symlink_to(x.resolve())
    etape2._ecrire(copie / "labo" / "banc" / "variantes" / f"{c.v['nom']}.json", c.v)
    (copie / "rapports" / "scelle").mkdir(parents=True)
    shutil.copy(scelle.REGISTRE, copie / "rapports" / "scelle" / "registre.json")
    fiche = json.loads((c.dossier / "relances.json").read_text(encoding="utf-8"))
    liste = fiche["relances"][0]["enregistre"]
    (copie / liste).parent.mkdir(parents=True)
    shutil.copy(c.ch["table"], copie / liste)
    etape2._ecrire(copie / "rapports" / "etape2" / "champion.json", fiche)
    sc = etape2._lire(c.ch["score"])
    etape2._ecrire(copie / "rapports" / "boucles" / "etat.json", {"champions": {"2": {
        "table": liste, "sha256": sc["sha256_table"], "empreinte_table": sc["score"].get("empreinte_table") or score.empreinte_table(score.lire_table(c.ch["table"])),
        "periode": list(c.periode), "score": sc["score"].get("score") or 0.0}}})
    r = subprocess.run([sys.executable, "outils/reproduire.py", "--etape", "2"], cwd=copie, capture_output=True, text=True)
    res = etape2._lire(copie / "rapports" / "etape2" / "reproductibilite.json") or {"identique": False, "raison": (r.stdout + r.stderr)[-2000:]}
    shutil.rmtree(copie, ignore_errors=True)
    return c.ecrire("reproductibilite.json", res)


def en_clair(etape: str, r: dict) -> dict:
    """L'essentiel de chaque réponse, pour pieces.json et l'écran."""
    cles = {"generateur": ("memes_decisions_au_bit_pres", "meme_liste_d_ordres", "decisions", "ecarts"),
            "temoin": ("bat_le_hasard", "p_valeur", "memes_ordres_que_le_champion", "score_strategie", "n_variantes", "seuil_corrige", "ordres_strategie",
                       "trades_strategie", "raison", "raisons"),
            "causalite": ("causal", "memes_decisions_que_le_champion", "n_coupes", "essais", "n_ecarts", "raison"),
            "rejeu": ("tient_au_tick", "memes_ordres_que_le_champion", "score_rapide", "score_au_tick", "raisons"),
            "reproduction": ("identique", "n_ecarts", "raison", "erreur", "duree_s")}
    if etape == "stabilite":
        return {"stable": r["stable"], "raison": r.get("raison"), "periodes": r["periodes"].get("ok"), "raison_des_periodes": r["periodes"].get("raison"), "controle": r["controle"].get("raison"), "voisins_sans_ordre": r.get("voisins_sans_ordre") or [],
                "voisins": {k: r["voisins"].get(k) for k in ("ok", "raison", "n_voisins", "reglages_sans_les_deux_cotes", "reglages_qui_ne_tiennent_pas", "voisins_invalides", "voisins_perdants")}}
    if etape == "temoin":                                                  # « trades_moyens » ne se compare à rien (outils/temoin.py)
        return {k: r.get(k) for k in cles[etape]} | {"ordres_moyens_des_temoins": {t: (r.get(t) or {}).get("ordres_moyens") for t in ("jour_et_sens", "jour_seul")}}
    if etape == "reproduction":
        return {k: r.get(k) for k in cles[etape]} | {"compare_a": [x.get("compare_a") for x in r.get("fichiers") or []]}
    return {k: r.get(k) for k in cles[etape]} if etape in cles else r


COUPES_MANQUANTES = "coupes seulement"               # outils/causalite.py : trop peu de coupes pour conclure
REPONSES = {"temoin": "bat_le_hasard", "causalite": "causal", "rejeu": "tient_au_tick", "stabilite": "stable"}


def panne(etape: str, r: dict) -> str | None:
    """Pourquoi cette étape n'a pas donné sa pièce, None si elle l'a donnée. `r` : réponse de l'étape (`en_clair`). Un juge qui a
    jugé et répond non n'est pas en panne ; un juge qui a refusé l'entrée, qui n'a pas pu noter, ou qui n'a pas reconnu le champion, l'est."""
    if etape == "banc" and r["verdict"] != "OK":
        return f"la liste du banc n'est pas notée par le juge du score : {r['verdict']} {r.get('raisons') or ''}".strip()
    if etape == "generateur" and not (r["memes_decisions_au_bit_pres"] and r["meme_liste_d_ordres"]):
        return f"le générateur ne redonne pas la liste du champion : {r['ecarts'] or 'les ordres diffèrent'}"
    if etape == "temoin" and (r["raison"] or not r["memes_ordres_que_le_champion"]):
        return r["raison"] or "liste non reconnue"
    if etape == "causalite" and ((r["raison"] or "").startswith("entrée refusée") or COUPES_MANQUANTES in (r["raison"] or "") or not r["memes_decisions_que_le_champion"]):
        return r["raison"] or "décisions non reconnues"
    if etape == "rejeu":                                                   # deux vrais non : le score au tick est négatif, ou bien plus petit que le rapide
        autres = [x for x in r["raisons"] or [] if not (x.startswith("score au tick négatif ou nul") or (" garde moins de " in x and r.get("score_rapide") is not None))]
        return " ; ".join(autres) or (None if r["memes_ordres_que_le_champion"] else "liste non reconnue")
    if etape == "stabilite":
        v, vides = r["voisins"], r.get("voisins_sans_ordre") or []        # deux voisins qui ne jouent plus se ressemblent : c'est un non
        refuses = [x for x in v["voisins_invalides"] or [] if not any(x.startswith(f"{y} : exactement les gains de « {z} »") for y in vides for z in vides)]
        return r["raison"] or r.get("raison_des_periodes") or (v["raison"] if not v["ok"] else None) or (f"voisins invalides : {refuses}" if refuses else None)
    if etape == "reproduction" and not r["identique"]:
        return f"la relance ne redonne pas la liste : {r['raison'] or r['n_ecarts']}"
    return None


def _memoire_go() -> float:
    """Mémoire au plus haut de ce programme ou du plus gros programme qu'il a lancé (Go)."""
    return round(max(resource.getrusage(x).ru_maxrss for x in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)) / 1e6, 2)


def faire(c: Champion, etape: str, apprentissage: bool = False, pause_apres: float | None = None) -> dict:
    t0 = time.time()
    resume = etape2._lire(c.dossier / "pieces.json") or {"symbole": c.sym, "variante": c.v["nom"], "protocole": c.protocole, "etapes": {}}
    resume["etapes"][etape] = {"panne": "étape commencée, jamais finie"}       # si elle plante, l'ancienne réponse ne reste pas
    c.ecrire("pieces.json", resume)
    if etape != "banc":
        etape2.rapport_a_jour(c.sym, c.protocole, c.v)
    f = {"banc": faire_banc, "generateur": faire_generateur, "temoin": faire_temoin, "causalite": faire_causalite, "rejeu": faire_rejeu,
         "stabilite": faire_stabilite, "relances": faire_relances, "reproduction": faire_reproduction}
    try:
        r = en_clair(etape, faire_voisins(c, apprentissage, pause_apres) if etape == "voisins" else f[etape](c))
    except EnPause as e:
        r = {"en_pause": str(e), "panne": f"en pause : {e}"}
    else:
        r["panne"] = panne(etape, r)
    r |= {"duree_s": round(time.time() - t0, 1), "memoire_go": _memoire_go()}
    resume["etapes"][etape] = r
    c.ecrire("pieces.json", resume)
    print(json.dumps({"etape": etape, **r}, ensure_ascii=False, default=float), flush=True)
    return r


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("symbole")
    p.add_argument("--variante", required=True)
    p.add_argument("--protocole", required=True, choices=("long", "court", "essai"))
    p.add_argument("--seulement", nargs="+", default=None, choices=REPETITION, help="étapes à faire (toutes par défaut, dans l'ordre)")
    p.add_argument("--apprentissage", action="store_true", help="voisins : aussi ceux des réglages de l'apprentissage (banc refait à chaque fois)")
    p.add_argument("--fils", type=int, default=1, help="étape « banc » seulement : les voisins et la relance prennent les fils du banc jugé")
    p.add_argument("--pause-apres", type=float, default=None, metavar="SECONDES", help="voisins de l'apprentissage : ne plus en commencer après cette durée")
    p.add_argument("--bac-a-sable", default=None, metavar="DOSSIER", help="répétition : rapports et journaux dans ce dossier")
    a = p.parse_args()
    if a.bac_a_sable:
        installer(Path(a.bac_a_sable))
    elif a.protocole == "essai":
        p.error("le protocole « essai » ne sert qu'à la mise au point : donner --bac-a-sable")
    etapes = a.seulement or (REPETITION if a.bac_a_sable else ETAPES)
    c = Champion(a.symbole, a.protocole, etape2.lire_variante(a.variante), a.fils)
    if len(etapes) == 1:
        r = faire(c, etapes[0], a.apprentissage, a.pause_apres)
        return PAUSE if "en_pause" in r else 1 if r["panne"] else 0
    base = [x for x in sys.argv[1:]]
    if "--seulement" in base:                                              # les étapes sont redonnées une à une
        i = base.index("--seulement")
        base = base[:i] + base[i + 1 + len(a.seulement):]
    codes = {}
    for e in etapes:
        codes[e] = subprocess.run([sys.executable, "-m", "labo.banc.pieces", *base, "--seulement", e], cwd=RACINE).returncode
        if codes[e] == PAUSE:                                              # la suite a besoin de cette étape entière
            print(f"EN PAUSE à l'étape {e} : relancer avec --seulement {' '.join(etapes[etapes.index(e):])}")
            return PAUSE
    code, texte = bilan(codes, (etape2._lire(c.dossier / "pieces.json") or {}).get("etapes", {}))
    print(texte)
    return code


def bilan(codes: dict[str, int], reponses: dict[str, dict]) -> tuple[int, str]:
    """(code retour, phrase) de la trousse, d'après le code de chaque étape et sa réponse dans pieces.json."""
    pannes = [f"{e} ({(reponses.get(e) or {}).get('panne') or f'code {x}'})" for e, x in codes.items() if x]
    non = [e for e in codes if e in REPONSES and not codes[e] and not reponses[e][REPONSES[e]]]
    dit = f"EN PANNE : {' ; '.join(pannes)}" if pannes else "PIÈCES FAITES"
    return int(bool(pannes)), dit + (f". Le juge a répondu non : {', '.join(non)}" if non else "")


if __name__ == "__main__":
    sys.exit(main())
