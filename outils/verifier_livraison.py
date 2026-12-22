"""JUGE — vérification finale de la livraison (étape 11).

Renvoie 0 seulement si :
  * toutes les portes (1 à 10) sont franchies MAINTENANT : outils/porte.py les réévalue. Les portes 1, 8, 9 et 10 le sont en entier
    (juges relancés, plusieurs heures possibles) ; les portes 2 à 7 par leurs liens (journaux, fichiers, score du champion
    recalculé). La ligne de chaque porte dit laquelle des deux lectures a été faite. Chaque porte_<n>.json est aussi celui de git ;
  * toutes les épreuves anti-bug sont réussies avec leur preuve ;
  * les données scellées ont servi une seule fois ;
  * le verdict vient du calcul (outils/verdict_final.py), c'est le seul inscrit au registre, et VERDICT.md dit la même chose, en
    citant en tête, avant le premier sous-titre, chaque étape passée par « limite atteinte », par cette phrase exacte, seule dans son
    paragraphe ou son point de liste (`verdict_final.py` l'affiche toute prête) :
        Étape 5 passée par « limite atteinte », lignes excusées : 2. Plateau ; 1. Alternatives.
    Une autre phrase qui parle de « limite atteinte » en tête (pour la nier, ou l'expliquer) est refusée : sa place est dans le détail ;
  * le zip livraison/ScalpIA_v1.0.zip est complet, sans fichier vide ; chaque fichier qui a son original dans le projet
    (ORIGINAUX) en est la copie exacte ; les rapports MT5 et les trades livrés sont ceux de l'épreuve finale ;
  * les juges sont intacts.

Si les seuls points manquants sont des actions que seul le propriétaire peut faire (se connecter à MT5, refaire un
test sur son compte, ...), le script affiche « LIVRAISON PARTIELLE », les liste et renvoie aussi 0 ; le verdict
doit alors être NON VALIDÉ.

    python outils/verifier_livraison.py
"""
from __future__ import annotations

import hashlib
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import empreintes, porte  # noqa: E402

ZIP = "livraison/ScalpIA_v1.0.zip"
FICHIERS = ["ScalpIA.mq5", "ScalpIA.ex5", "LISEZ-MOI.md", "VERDICT.md", "SURVEILLANCE.md"]
DOSSIERS = ["reentrainer/", "preuves/"]
PREUVES = {"classement des indices": "preuves/classement_indices.json", "étapes": "preuves/ETAPES.md", "tours": "preuves/TOURS.md",
           "épreuves anti-bug": "preuves/epreuves_antibug.json", "rapports MT5": "preuves/rapports_mt5/", "trades": "preuves/trades/"}
# fichier du zip (ou dossier, avec « / ») : son original dans le projet. Le reste (documents écrits pour la livraison) a son
# original dans livraison/, sous le même nom.
ORIGINAUX = {"ScalpIA.mq5": "mt5/ScalpIA.mq5", "ScalpIA.ex5": "mt5/ScalpIA.ex5", "reentrainer/": "reentrainer/", "preuves/TOURS.md": "docs/TOURS.md", "preuves/ETAPES.md": "docs/ETAPES.md",
             "preuves/classement_indices.json": "rapports/etape2/classement.json", "preuves/epreuves_antibug.json": "rapports/etape9/epreuves.json",
             "preuves/rapports_mt5/": "rapports/etape10/epreuve/", "preuves/trades/": "rapports/etape10/epreuve/"}
PORTES_ENTIERES = (1, 8, 9, 10)


def _sha_octets(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _mot_verdict(texte: str) -> str | None:
    """Le verdict annoncé par un texte ; None s'il n'en annonce aucun, ou plusieurs. Il s'écrit « VERDICT : VALIDÉ » ou « VERDICT : NON VALIDÉ »,
    en mots entiers ; blancs répétés, casse et marques de mise en forme ne comptent pas. Tout autre emploi du mot (« INVALIDÉ », « presque
    VALIDÉ ») rend le texte illisible, donc refusé."""
    simple = re.sub(r"\s+", " ", re.sub(r"[*_`#]", "", unicodedata.normalize("NFC", texte))).upper()
    dits = re.findall(r"(?<!\w)VERDICT ?: ?(NON VALIDÉ|VALIDÉ)(?!\w)", simple)
    tous = re.findall(r"\w*VALIDÉ\w*", simple)
    return dits[0] if len(set(dits)) == 1 and len(dits) == len(tous) else None


def _preuves_de_l_epreuve(noms: list[str], racine: Path) -> list[str]:
    """Le rapport du testeur et la liste jugée de l'épreuve finale sont-ils dans le zip ?"""
    e = porte._dict(racine / "rapports" / "etape10" / "epreuve" / "epreuve.json")
    voulus = [("preuves/trades/", e.get("table"))] + ([("preuves/rapports_mt5/", e["rapport_mt5"])] if e.get("rapport_mt5") else [])
    return [f"absent : {d}{nom} (pièce de l'épreuve finale)" for d, nom in voulus if f"{d}{nom}" not in noms]


def _une_porte(n: int, racine: Path) -> tuple[bool, str, dict]:
    """La porte n, réévaluée maintenant ; et son fichier, qui doit être celui enregistré dans git."""
    entiere = n in PORTES_ENTIERES
    r = porte.evaluer(n, racine, liens=not entiere)
    j = porte._porte_enregistree(n, racine)
    f = racine / "rapports" / "portes" / f"porte_{n}.json"
    limite = j.get("limite_atteinte") if isinstance(j.get("limite_atteinte"), dict) else {}
    gardees = porte.defauts_des_lignes_gardees(n, j, r["lignes"])
    gardees += ["la « limite atteinte » qui l'a ouverte n'est plus prouvée"] if limite and not r["limite_atteinte"] else []
    excusees = set(limite.get("lignes") or []) if r["limite_atteinte"] and not gardees else set()
    fausses = [x["ligne"] for x in r["lignes"] if not x["ok"] and x["ligne"] not in excusees]
    fichier = j.get("franchie") is True and j.get("juge") == "outils/porte.py" and j.get("empreinte_juges") == empreintes.empreinte_globale(racine) \
        and empreintes.tete_git(f) == f.read_bytes()
    detail = ("réévaluée en entier" if entiere else "relue par ses liens (journaux, fichiers, score recalculé)") + (" ; passée par « limite atteinte »" if limite else "")
    detail += f" ; lignes fausses : {fausses or 'aucune'}" + ("" if fichier else f" ; porte_{n}.json absent, non franchi, d'autres juges, ou pas celui de git")
    detail += f" ; porte_{n}.json : {' ; '.join(gardees)}" if gardees else ""
    return not fausses and fichier and not gardees, detail, {"limite": [str(x) for x in limite.get("lignes") or []] if limite else None, "mentions": r["mentions"]}


def _defauts_du_zip(z: Path, racine: Path) -> tuple[list[str], str | None]:
    """(défauts, texte de VERDICT.md) : fichiers absents, vides, en double, ou différents de leur original."""
    with zipfile.ZipFile(z) as f:
        noms = [x for x in f.namelist() if not x.endswith("/")]
        contenus = {x: f.read(x) for x in noms}
    d = [f"absent : {x}" for x in FICHIERS if x not in contenus]
    d += [f"absent : {x}" for x in DOSSIERS if not any(n.startswith(x) for n in noms)]
    d += [f"absent : preuves, {k}" for k, v in PREUVES.items() if not any(n.startswith(v) if v.endswith("/") else n == v for n in noms)]
    d += _preuves_de_l_epreuve(noms, racine)
    d += [f"en double : {x}" for x in sorted({x for x in noms if noms.count(x) > 1})]
    d += [f"vide : {x}" for x, b in contenus.items() if not b.strip()]
    for nom, octets in contenus.items():
        cle = nom if nom in ORIGINAUX else next((k for k in ORIGINAUX if k.endswith("/") and nom.startswith(k)), None)
        if ".." in Path(nom).parts or nom.startswith("/"):
            d.append(f"nom refusé : {nom}")
            continue
        original = racine / (ORIGINAUX[cle] + (nom[len(cle):] if cle.endswith("/") else "") if cle else f"livraison/{nom}")
        d += [] if original.is_file() and _sha_octets(original.read_bytes()) == _sha_octets(octets) else [f"différent de son original, ou sans original : {nom} ({original.relative_to(racine)})"]
    verdict = contenus.get("VERDICT.md")
    return d, None if verdict is None else verdict.decode("utf-8", "replace")


def _propre(texte: str) -> str:
    """Sans casse, blancs répétés ni marques de mise en forme."""
    return " ".join(re.sub(r"[*_`#]", "", unicodedata.normalize("NFC", texte)).lower().replace("’", "'").split())


PHRASE_DE_LIMITE = re.compile(r"(?:[-•] )?étape (\d+) passée par « ?limite atteinte ?», lignes? excusées? : (.+?)\.?")


def _phrases_de_limite(tete: str) -> list[str]:
    """Les paragraphes (ou les points d'une liste, ou les lignes qui commencent par « Étape ») qui parlent de « limite atteinte »."""
    return [x for x in map(_propre, re.split(r"\n\s*\n|\n(?=\s*[-*•] )|\n(?=[\s*_]*[ÉEé]tape \d)", tete)) if "limite atteinte" in x]


def _limites_citees(phrases: list[str]) -> tuple[dict[int, set[str]], list[str]]:
    """({étape : lignes excusées citées}, phrases qui ne sont pas la phrase exacte)."""
    lues = [(x, PHRASE_DE_LIMITE.fullmatch(x)) for x in phrases]
    return {int(m[1]): set(m[2].split(" ; ")) for _, m in lues if m}, [x for x, m in lues if not m]


def _verdict_ecrit(texte: str | None, calcule: str | None, limites: dict[int, list[str]]) -> tuple[bool, str]:
    """VERDICT.md annonce le verdict calculé, et cite avant son premier sous-titre chaque étape passée par « limite atteinte », avec
    ses lignes excusées. `limites` : {étape : lignes excusées}."""
    if texte is None:
        return False, "VERDICT.md absent du zip"
    tete = re.split(r"(?m)^## ", texte)[0]
    citees, autres = _limites_citees(_phrases_de_limite(tete))
    attendues = {n: {_propre(x) for x in lignes} for n, lignes in limites.items()}
    oubliees = [f"Étape {n} passée par « limite atteinte », lignes excusées : {' ; '.join(lignes)}" for n, lignes in limites.items() if citees.get(n) != attendues[n]]
    fausses = [f"étape {n}" for n in citees if n not in limites] + [x[:120] for x in autres]
    dit = _mot_verdict(tete)
    return dit is not None and dit == calcule and not oubliees and not fausses, (f"VERDICT.md : {dit} ; calcul : {calcule} ; phrases à écrire en tête, telles quelles : {oubliees or 'aucune'} ; "
        f"phrases de tête sur la « limite atteinte » à retirer ou à corriger : {fausses or 'aucune'}")


def _outils_de_suivi(racine: Path) -> tuple[bool, str]:
    ok = all(porte._existe(x, racine) for x in ("outils/analyser_demo.py", "docs/A_FAIRE_PAR_MOI.md")) and (racine / "reentrainer").is_dir()
    return ok, "outils/analyser_demo.py, reentrainer/, docs/A_FAIRE_PAR_MOI.md"


def verifier(racine: Path = RACINE) -> dict:
    racine = Path(racine)
    vj = porte._dict(racine / "rapports" / "etape10" / "verdict.json")
    epreuves = porte._dict(racine / "rapports" / "etape9" / "epreuves.json")
    limites, a_faire, relu = {}, [], {}

    def une_porte(n: int) -> tuple[bool, str]:
        ok, detail, infos = _une_porte(n, racine)
        limites.update({n: infos["limite"]} if infos["limite"] is not None else {})
        a_faire.extend(f"étape {n} : {m}" for m in infos["mentions"] if "propriétaire" in m or "MT5" in m)
        return ok, detail

    def verdict() -> str:
        relu.update(porte.verdict_recalcule(vj, racine))
        return f"enregistré : {vj.get('verdict')} ; recalculé : {relu['verdict']}"

    def zip_complet() -> tuple[bool, str]:
        z = racine / ZIP
        porte._exiger(z.is_file(), f"{ZIP} absent")
        defauts, relu["texte"] = _defauts_du_zip(z, racine)
        return not defauts, f"{ZIP} ; défauts : {defauts[:8] or 'aucun'}"

    L = [porte._juger(f"Porte de l'étape {n} franchie", lambda n=n: une_porte(n), False) for n in range(1, 11)]
    L += [porte._juger(f"Épreuve anti-bug {nom}", lambda nom=nom: porte.epreuve_antibug(nom, epreuves, racine), False) for nom in porte.EPREUVES_ANTIBUG]
    L += [porte._juger("Données scellées utilisées une seule fois", lambda: porte.scelle_une_fois(racine), False),
          porte._juger("Verdict inscrit une seule fois au registre du scellé", lambda: porte.verdict_inscrit(vj, racine), False),
          porte._juger("Le verdict vient du calcul", verdict, False),
          porte._juger("Zip complet, chaque fichier égal à son original", zip_complet, False),
          porte._juger("VERDICT.md dit le verdict calculé, et les étapes passées par « limite atteinte »", lambda: _verdict_ecrit(relu.get("texte"), relu.get("verdict"), limites), False),
          porte._juger("Outils de suivi présents", lambda: _outils_de_suivi(racine), False),
          porte._juger("Juges intacts", lambda: porte._juges_intacts(racine, essais=False), False)]
    if relu.get("en_attente_du_proprietaire"):
        a_faire.append("refaire l'épreuve finale dans le testeur MT5, connecté au compte démo Fusion (voir docs/A_FAIRE_PAR_MOI.md)")
    tout = all(x["ok"] for x in L)
    if tout and a_faire and relu.get("verdict") != "NON VALIDÉ":
        L.append(porte._ligne("Livraison partielle : le verdict doit être NON VALIDÉ", False, f"verdict : {relu.get('verdict')}", False))
        tout = False
    return {"juge": "outils/verifier_livraison.py", "lignes": L, "tout_vrai": tout, "partielle": tout and bool(a_faire),
            "a_faire_par_le_proprietaire": a_faire, "limites_atteintes": sorted(limites), "lignes_excusees": limites, "verdict": relu.get("verdict")}


def main() -> int:
    r = verifier()
    for x in r["lignes"]:
        print(("[VRAI] " if x["ok"] else "[FAUX] ") + x["ligne"] + " — " + x["detail"])
    if r["limites_atteintes"]:
        for n, lignes in r["lignes_excusees"].items():
            print(f"Étape {n} passée par « limite atteinte », lignes excusées : " + " ; ".join(lignes))
    if not r["tout_vrai"]:
        print("LIVRAISON REFUSÉE.")
        return 1
    if r["partielle"]:
        print("LIVRAISON PARTIELLE — il reste des actions que seul le propriétaire peut faire :")
        for a in r["a_faire_par_le_proprietaire"]:
            print("  - " + a)
        print("Verdict :", r["verdict"])
        return 0
    print("LIVRAISON COMPLÈTE. Verdict :", r["verdict"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
