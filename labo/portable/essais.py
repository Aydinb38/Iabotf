"""Refait tous les essais du socle portable et ecrit rapports/etape3/preparation/socle_portable.json.

    python3 -m labo.portable.essais [--parties heures,variables,ticks,vrais,annees,vitesse] [--verrou FICHIER] [--travail DOSSIER] [--sortie FICHIER]

Le verdict juge une liste ecrite d'egalites (mesures_attendues) et de contre-epreuves. Une mesure absente est un echec. Avant de conclure,
chaque mesure est abimee puis effacee pour verifier que le verdict le voit. --verrou : fichier de verrou pris (flock) pendant les seules
parties qui lisent de vraies donnees de marche. Une partie non demandee garde sa reponse d'avant, et c'est dit.
Code 0 : tout a tourne et tout tient ; 1 : quelque chose ne tient pas ; 2 : un essai n'a pas tourne ; 3 : MetaTrader 5 absent.
"""
from __future__ import annotations

import os

for _v in ("NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import contextlib  # noqa: E402
import copy  # noqa: E402
import functools  # noqa: E402
import fcntl  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numba  # noqa: E402
import numpy as np  # noqa: E402

from labo.experiences.export_modele import mt5  # noqa: E402

from outils import temps  # noqa: E402

from . import bougies, essai_bougies, essai_heures, essai_long, essai_variables, generer, heures, series  # noqa: E402
from .primitives import BRUTES  # noqa: E402
from .variables import NOMS  # noqa: E402

SORTIE = mt5.RACINE / "rapports" / "etape3" / "preparation" / "socle_portable.json"
TITRES = {"heures": "point 1 : les heures", "variables": "points 3 a 7 : primitives et variables, series fabriquees",
          "ticks": "point 2 : bougies, ticks fabriques", "vrais": "points 2 et 5 : vrais ticks, chaine complete du robot",
          "annees": "points 6 et 7 : trois ans de vraies bougies", "vitesse": "point 8 : vitesse et memoire"}
FROIDES = ("hasard USTEC 2024-02-20", "hasard DE30 2023-10-10", "hasard AUS200 2021-09-20", "peu de ticks UK100", "zeros")
BRUTES_LABO = ("t", "o", "h", "l", "c", "n")
# bornes ecrites du verdict : une comparaison reduite a presque rien, ou un robot qui deciderait rarement, ne tient pas
SANS_DECISION = {"vrais": 1e-4, "ticks": 1e-3}       # part des bougies sans decision, au plus (ticks fabriques : pics tres nombreux)
AU_MOINS = {("variables", "egalites"): 300_000, ("variables", "avenir"): 1_000, ("variables", "depart_a_froid"): 50, ("ticks", "depart_quelconque"): 50_000,
            ("ticks", "second_indice", "depart_sur_un_pic"): 10_000, ("ticks", "second_indice", "avenir_des_ticks"): 200,
            ("annees", "depart_a_froid"): 300, ("annees", "avenir"): 100}
BOUGIES_AU_MOINS = {"ticks": 4_000, "second_indice": 10_000, "vrais": 20_000}         # vrais : par mois


def mesures_attendues(parties) -> list:
    """Toutes les egalites sur lesquelles s'appuie le rapport : (partie, chemin dans sa reponse)."""
    r = []
    if "heures" in parties:
        for nom in heures.INDICES:
            r += [("heures", ("egalites", f"{q}, {nom}")) for q in ("laboratoire contre Python, chaque minute",
                                                                 "laboratoire contre Python, secondes quelconques", "Python contre MQL5")]
        r.append(("heures", ("egalites", "Python contre MQL5, heure de New York, journee, serveur")))
    if "variables" in parties:
        r += [("variables", ("egalites", n)) for n in [*essai_variables.LIGNES, "journees_connues"]]
        r += [("variables", ("depart_a_froid", s, "egalites", n)) for s in FROIDES for n in NOMS]
        r += [("variables", ("avenir", "egalites", n)) for n in NOMS]
    colonnes = [f"laboratoire contre Python, {k}" for k in BRUTES_LABO] + [f"Python contre MQL5, {k}" for k in (*BRUTES, "decision t", "decision o", "decision ms", "comptes")]
    colonnes.append("decision du robot = ouverture de la bougie du laboratoire")
    colonnes += [f"seconde ecriture contre Python, {k}" for k in ("t", "n", "hau", "bai", "sm", "sx", "sd")]
    if "ticks" in parties:
        r += [("ticks", ("egalites", k)) for k in colonnes] + [("ticks", ("depart_quelconque", "a_partir_de_la_troisieme"))]
        r += [("ticks", ("second_indice", "depart_sur_un_pic", "a_partir_de_la_troisieme"))]
        r += [("ticks", ("second_indice", q, n)) for q in ("chaine_complete", "avenir_des_ticks") for n in NOMS]
    if "vrais" in parties:
        for sym, _, _ in essai_bougies.VRAIS:
            r += [("vrais", (sym, "egalites", k)) for k in [*colonnes, *(f"laboratoire contre Python mois par mois, {k}" for k in BRUTES_LABO)]]
            r += [("vrais", (sym, "chaine_complete", n)) for n in NOMS]
    if "annees" in parties:
        r += [("annees", ("depart_a_froid", "egalites", n)) for n in NOMS] + [("annees", ("avenir", "egalites", n)) for n in NOMS]
    return r


def _trouver(x, chemin):
    for k in chemin:
        x = x.get(k) if isinstance(x, dict) else None
    return x


def _tient(c) -> bool:
    return isinstance(c, dict) and c.get("identique") is True and c.get("differentes") == 0 and bool(c.get("valeurs"))


@functools.lru_cache(maxsize=None)
def instants_des_heures() -> tuple:
    """(chaque minute de 2019 a 2027, secondes quelconques que le laboratoire connait, secondes quelconques) : le nombre d'instants a comparer."""
    q = essai_heures.quelconques()
    connu = (q >= temps.secondes_depuis_date("2019-01-01")) & (q < temps.secondes_depuis_date("2030-12-31"))
    return int(essai_heures.minutes().size), int(connu.sum()), int(q.size)


def assez(rep: dict, p: str, chemin: tuple, valeurs: int) -> bool:
    """La comparaison porte-t-elle sur tout ce qu'elle doit comparer ? Nombre exact quand il se deduit d'ailleurs, sinon borne ecrite."""
    if p == "heures":
        m, connues, q = instants_des_heures()
        return valeurs == (m if "chaque minute" in chemin[1] else connues if "secondes" in chemin[1] else m + q)
    ici = {"vrais": lambda: _trouver(rep.get(p), chemin[:1]), "ticks": lambda: _trouver(rep.get(p), chemin[:1]) if chemin[0] == "second_indice" else rep.get(p)}
    if chemin[-1].endswith(", comptes"):
        return valeurs == len(bougies.COMPTES)
    if p in ici and ("chaine_complete" in chemin or "decision" in chemin[-1]):
        d = ici[p]() or {}
        return valeurs == (d.get("decisions") if chemin[0] == "second_indice" else _trouver(d, ("decision", "decisions")))
    if p in ici and "egalites" in chemin:
        return valeurs == (ici[p]() or {}).get("bougies")
    return valeurs >= next(n for debut, n in AU_MOINS.items() if (p, *chemin)[:len(debut)] == debut)


def verdict(rep: dict, parties) -> list:
    """Ce qui ne tient pas (liste vide : tout tient)."""
    rate = []
    for p, chemin in mesures_attendues(parties):
        c = _trouver(rep.get(p), chemin)
        if not _tient(c):
            rate.append(("ABSENTE : " if not isinstance(c, dict) or not c.get("valeurs") else "") + f"{p} / " + " / ".join(chemin))
        elif not assez(rep, p, chemin, c["valeurs"]):
            rate.append(f"TROP PEU DE VALEURS ({c['valeurs']}) : {p} / " + " / ".join(chemin))

    def exiger(vrai, quoi):
        if not vrai:
            rate.append(quoi)

    def vues(p, chemin, noms, cle=None):
        d = _trouver(rep.get(p), chemin) or {}
        for n in noms:
            v = d.get(n)
            exiger(((v or {}).get(cle, 0) if cle else (v or 0)) > 0, f"contre-epreuve absente ou non vue : {p} / {n}")
    if "heures" in parties:
        vues("heures", ("contre_epreuves",), [m[0] for m in essai_heures.MUTATIONS])
        exiger((_trouver(rep.get("heures"), ("instants_hors_calendrier_vus_par_les_deux",)) or 0) > 0, "heures : calendrier depasse jamais essaye")
    if "variables" in parties:
        v = rep.get("variables") or {}
        vues("variables", ("contre_epreuves",), essai_variables.MUTATIONS, "valeurs_differentes")
        vues("variables", ("avenir", "triches_vues"), essai_variables.TRICHES)
        refus = v.get("table_refusee") or {}
        exiger(set(refus) == set(essai_variables.LIGNES_INTERDITES) and all(str(x).startswith("refusee") for x in refus.values()),
               "variables : une ligne interdite est acceptee par la table, ou n'est pas essayee")
        for n in essai_variables.LIGNES:
            exiger((_trouver(v, ("valeurs_presentes", n)) or 0) > 0, f"variables : {n} est toujours manquante")
        exiger(_trouver(v, ("mt5", "ecarts_entre_bloc_du_robot_et_bloc_d_essai")) == 0, "variables : le bloc du robot differe du bloc d'essai")
        exiger(set(v.get("series") or {}) == set(series.NOMS_SERIES), "variables : series d'essai manquantes")
        for ancien, c in (v.get("aujourd_hui") or {"aucune": {"origine": "meme", "ecart_max": 9}}).items():
            exiger(c["origine"] != "meme" or c["ecart_max"] <= 1e-6, f"variables : {ancien} n'est pas la variable d'aujourd'hui")
    if "ticks" in parties:
        vues("ticks", ("contre_epreuves",), essai_bougies.MUTATIONS)
        vues("ticks", ("second_indice", "contre_epreuves"), essai_bougies.CONTRE_EPREUVES_SECOND)
        exiger((_trouver(rep.get("ticks"), ("comptes", "decisions_retardees")) or 0) > 0, "ticks : aucun premier tick suspect essaye")
        s = _trouver(rep.get("ticks"), ("second_indice",)) or {}
        exiger((s.get("decisions") or 0) >= BOUGIES_AU_MOINS["second_indice"], "ticks / second indice : trop peu de decisions")
        exiger(s.get("decisions") == s.get("bougies"), "ticks / second indice : des bougies sans decision")
        for cle in ("dont_la_cloture_connue_n_est_pas_la_definitive", "dont_la_bougie_n_existait_pas_encore"):
            exiger((_trouver(s, ("second_indice_provisoire", cle)) or 0) >= 100, f"ticks / second indice / {cle} : cas trop rare pour etre essaye")
        exiger((_trouver(s, ("depart_sur_un_pic", "premiere_bougie_absente_du_calcul_entier")) or 0) >= 100, "ticks : aucun depart sur une minute retiree")
        exiger(_trouver(s, ("mt5", "avertissements")) == 0, "ticks / second indice : avertissement de MetaEditor")
    for p, d, mois in [("ticks", rep.get("ticks"), 1)] * ("ticks" in parties) + [("vrais", _trouver(rep.get("vrais"), (x[0],)), len(x[1])) for x in essai_bougies.VRAIS if "vrais" in parties]:
        n, decisions, sans = (d or {}).get("bougies") or 0, _trouver(d, ("decision", "decisions")), _trouver(d, ("decision", "bougies_sans_decision"))
        ou = f"{p} / {(d or {}).get('indice', '')}"
        exiger(n >= BOUGIES_AU_MOINS[p] * mois, f"{ou} : trop peu de bougies ({n})")
        exiger(decisions is not None and sans is not None and decisions + sans == n and sans <= SANS_DECISION[p] * n,
               f"{ou} : bougies sans decision du robot : {sans} sur {n} (au plus {SANS_DECISION[p]:g} de part)")
    for p, chemin in [("variables", ("depart_a_froid", s)) for s in FROIDES if "variables" in parties] + ([("annees", ("depart_a_froid",))] if "annees" in parties else []):
        d = _trouver(rep.get(p), chemin) or {}
        for cle in ("une_bougie_de_moins", "depart_quelconque"):
            exiger(_trouver(d, (cle, "autre_valeur")) == 0, f"{p} / {' / '.join(chemin)} / {cle} : une valeur fausse au lieu d'une valeur manquante")
            exiger((_trouver(d, (cle, "manquante")) or 0) > 0, f"{p} / {' / '.join(chemin)} / {cle} : l'historique declare n'est jamais necessaire")
    for p in ("variables", "ticks"):
        exiger(p not in parties or _trouver(rep.get(p), ("mt5", "avertissements")) == 0, f"{p} : avertissement de MetaEditor")
    if "vrais" in parties:
        for sym, _, _ in essai_bougies.VRAIS:
            exiger(_trouver(rep.get("vrais"), (sym, "mt5", "avertissements")) == 0, f"vrais / {sym} : avertissement de MetaEditor")
            for n in NOMS:
                exiger((_trouver(rep.get("vrais"), (sym, "valeurs_presentes", n)) or 0) > 0, f"vrais / {sym} : {n} toujours manquante")
        exiger(any((_trouver(rep.get("vrais"), (x[0], "second_indice_provisoire", "dont_la_cloture_connue_n_est_pas_la_definitive")) or 0) > 0
                   for x in essai_bougies.VRAIS), "vrais : aucun second indice a tick suspect")
        filtre = _trouver(rep.get("vrais"), ("filtre_du_laboratoire_sur_toute_la_zone_de_recherche",)) or {}
        # tous les indices sauf CA60, dont le laboratoire n'a pas de ticks
        exiger(len(filtre) == len(heures.INDICES) - 1 and all(x.get("ticks_gardes") for x in filtre.values()), "vrais : comptes du filtre des pics absents")
    if "vitesse" in parties:
        exiger((_trouver(rep.get("vitesse"), ("six_ans", "secondes")) or 0) > 0, "vitesse : mesure absente")
    return rate


def fichiers_perimes() -> list:
    return [f"genere/{nom} n'est pas a jour : python3 -m labo.portable.generer" for nom, texte in generer.fichiers().items()
            if not (generer.GENERE / nom).exists() or (generer.GENERE / nom).read_text(encoding="ascii") != texte]


def controle_du_juge(rep: dict, parties) -> dict:
    """Abime chaque mesure attendue, la reduit a une seule valeur, puis l'efface : le verdict doit changer a chaque fois. De meme pour les
    autres exigences chiffrees (DEGATS)."""
    liste, base, non_vues, n = mesures_attendues(parties), len(verdict(rep, parties)), [], 0
    for p, chemin in liste:
        c = _trouver(rep.get(p), chemin)
        if not isinstance(c, dict):
            continue
        garde, vu = copy.copy(c), True
        for degat in ({"differentes": 1, "identique": False}, {"valeurs": 1}, None):
            c.clear()
            c.update(garde | degat if degat else {})
            vu &= len(verdict(rep, parties)) > base or not _tient(garde)
        c.clear()
        c.update(garde)
        n += 1
        if not vu:
            non_vues.append(f"{p} / " + " / ".join(chemin))
    autres = 0
    for (*chemin, cle), faux in DEGATS:
        d = _trouver(rep, chemin)
        if not isinstance(d, dict) or cle not in d:
            continue
        garde, vu = d[cle], True
        for x in (faux, None):
            d[cle] = x
            vu &= len(verdict(rep, parties)) > base
        d[cle] = garde
        autres += 1
        if not vu:
            non_vues.append(" / ".join((*chemin, cle)))
    return {"mesures_jugees": len(liste), "abimees_reduites_et_effacees": n, "autres_exigences_abimees": [autres, len(DEGATS)], "non_vues": non_vues}


# (chemin dans la reponse, valeur fausse) : ce que le verdict doit voir en dehors des egalites
DEGATS = [
    *[(("vrais", x[0], "decision", cle), faux) for x in essai_bougies.VRAIS for cle, faux in (("bougies_sans_decision", 1000), ("decisions", 100))],
    *[(("vrais", x[0], "bougies"), 100) for x in essai_bougies.VRAIS],
    (("vrais", "filtre_du_laboratoire_sur_toute_la_zone_de_recherche"), {}),
    (("ticks", "decision", "bougies_sans_decision"), 1000), (("ticks", "second_indice", "decisions"), 100), (("ticks", "second_indice", "second_indice_provisoire"), {}),
    (("ticks", "second_indice", "contre_epreuves"), {}), (("variables", "table_refusee", "fenetre nulle, moyenne"), "ACCEPTEE"), (("variables", "aujourd_hui"), {}),
    (("vitesse", "six_ans"), {})]


@contextlib.contextmanager
def verrou(fichier: str | None):
    if not fichier:
        yield
        return
    with open(fichier, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--parties", default=",".join(TITRES))
    a.add_argument("--verrou")
    a.add_argument("--travail", help="dossier de travail (par defaut : un dossier neuf, efface a la fin)")
    a.add_argument("--sortie", default=str(SORTIE))
    o = a.parse_args()
    demandees = o.parties.split(",")
    if set(demandees) - set(TITRES):
        a.error(f"parties inconnues : {sorted(set(demandees) - set(TITRES))}")
    if not mt5.installe():
        print(f"MetaTrader 5 n'est pas installe dans {mt5.TERMINAL} : aucune egalite ne peut etre verifiee.")
        return 3
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    if o.travail:
        Path(o.travail).mkdir(parents=True, exist_ok=True)
        return refaire(o, demandees, Path(o.travail))
    with tempfile.TemporaryDirectory(prefix="socle_portable_") as t:
        return refaire(o, demandees, Path(t))


def empreinte() -> str:
    """Etat de tout le code du socle : une partie gardee d'un autre passage ne compte que si rien n'a change depuis."""
    ici = Path(__file__).parent
    h = hashlib.sha256()
    for f in sorted([*ici.glob("*.py"), *ici.glob("*.mqh"), *ici.glob("genere/*.mqh")]):
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()[:16]


def ecrire(sortie: Path, rap: dict) -> None:
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(rap, ensure_ascii=False, indent=1, default=lambda x: x.item()) + "\n", encoding="utf-8")


def refaire(o, demandees, travail: Path) -> int:
    sortie = Path(o.sortie)
    rap = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else {}
    rap["commande"] = "python3 -m labo.portable.essais"
    rap["versions"] = {"python": platform.python_version(), "numpy": np.__version__, "numba": numba.__version__}
    rep, code = rap.setdefault("parties", {}), 0

    def annees():
        lu = essai_long.lire_annees(lambda: verrou(o.verrou))
        return essai_long.annees(*lu)                    # le calcul ne lit plus de donnees : hors du verrou

    def vrais():
        r = {}
        for sym, mois, autre in essai_bougies.VRAIS:     # le verrou est rendu entre deux indices
            with verrou(o.verrou):
                r[sym] = essai_bougies.vrai_indice(sym, mois, autre, travail)
        with verrou(o.verrou):
            r["filtre_du_laboratoire_sur_toute_la_zone_de_recherche"] = essai_bougies.frequence_des_pics()
        return r
    faire = {"heures": lambda: essai_heures.lancer(travail), "variables": lambda: essai_variables.lancer(travail),
             "ticks": lambda: essai_bougies.fabriques(travail), "vrais": vrais, "annees": annees, "vitesse": essai_long.vitesse}
    for p in demandees:
        print(f"{TITRES[p]}...", flush=True)
        t0 = time.time()
        rep.pop(p, None)
        try:
            avant = empreinte()
            rep[p] = faire[p]() | {"code": avant, "date": time.strftime("%Y-%m-%d %H:%M")}
            rep[p]["duree_totale_s"] = round(time.time() - t0)
        except (mt5.Echec, OSError) as e:
            print(f"  ESSAI NON TERMINE : {e}", flush=True)
            code = 2
        ecrire(sortie, rap)
        print(f"  fini en {time.time() - t0:.0f} s", flush=True)
    rap = json.loads(sortie.read_text(encoding="utf-8"))            # le verdict juge ce qui est ecrit dans le fichier
    rep, toutes = rap["parties"], list(TITRES)
    rate = verdict(rep, toutes) + fichiers_perimes()
    rate += [f"{p} : mesure faite avec un autre etat de labo/portable, a refaire" for p in toutes if p in rep and rep[p].get("code") != empreinte()]
    rap["controle_du_juge"] = controle = controle_du_juge(rep, toutes)
    rate += [f"juge aveugle : {x}" for x in controle["non_vues"]]
    if len(set(controle["autres_exigences_abimees"])) != 1:
        rate.append("juge : des exigences n'ont pas pu etre abimees, leur mesure est absente")
    rap["ne_tient_pas"] = rate
    rap["verdict"] = "TOUT TIENT" if not rate and not code else "NE TIENT PAS"
    ecrire(sortie, rap)
    for p in toutes:
        if p not in demandees and p in rep:
            print(f"ATTENTION : {TITRES[p]} : reponse gardee du {rep[p].get('date')} ; pas refaite ici")
    print(f"Juge : {controle['mesures_jugees']} egalites attendues, {controle['abimees_reduites_et_effacees']} abimees, reduites a une valeur puis effacees une par une, "
          f"{controle['autres_exigences_abimees'][0]} autres exigences abimees, "
          f"{len(controle['non_vues'])} degats non vus")
    for x in rate[:40]:
        print(f"  NE TIENT PAS : {x}")
    print(f"VERDICT : {rap['verdict']}" + (f" ({len(rate)} points)" if rate else " : toutes les egalites sont tenues, dans le vrai MT5"))
    print(f"Resultats : {sortie}")
    return code or (1 if rate else 0)


if __name__ == "__main__":
    sys.exit(main())
