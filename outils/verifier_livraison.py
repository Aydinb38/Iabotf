"""JUGE — vérification finale de la livraison (étape 11).

Renvoie 0 seulement si :
  * toutes les portes (1 à 10) sont passées, avec les juges actuels ;
  * toutes les épreuves anti-bug sont réussies avec leur preuve ;
  * les données scellées ont servi une seule fois ;
  * le verdict vient du calcul (outils/verdict_final.py) et VERDICT.md dit la même chose ;
  * le zip livraison/ScalpIA_v1.0.zip est complet et contient bien le .mq5 et le .ex5 testés ;
  * les juges sont intacts.

Si les seuls points manquants sont des actions que seul le propriétaire peut faire (se connecter à MT5, refaire un
test sur son compte, ...), le script affiche « LIVRAISON PARTIELLE », les liste et renvoie aussi 0 ; le verdict
doit alors être NON VALIDÉ.

    python outils/verifier_livraison.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import empreintes, verdict_final  # noqa: E402

ZIP = "livraison/ScalpIA_v1.0.zip"
FICHIERS = ["ScalpIA.mq5", "ScalpIA.ex5", "LISEZ-MOI.md", "VERDICT.md", "SURVEILLANCE.md"]
DOSSIERS = ["reentrainer/", "preuves/"]
PREUVES = {"classement des indices": "preuves/classement_indices", "étapes": "preuves/ETAPES.md", "tours": "preuves/TOURS.md",
           "épreuves anti-bug": "preuves/epreuves_antibug", "rapports MT5": "preuves/rapports_mt5/", "trades": "preuves/trades/"}
EPREUVES_ANTIBUG = ["compilation_vierge", "predictions_ia_mt5_python", "trades_ex5_et_moteur", "test_complet_sans_erreur",
                    "coupure_et_redemarrage", "marche_ferme_spread_gap_refus", "capital_lot_marge", "graphique_double_suffixe_mode",
                    "fonctionnement_prolonge"]
REUSSI, PROPRIETAIRE = "REUSSI", "A_FAIRE_PAR_LE_PROPRIETAIRE"


def _json(chemin: Path):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _sha_octets(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha(chemin: Path) -> str | None:
    try:
        return _sha_octets(chemin.read_bytes())
    except OSError:
        return None


def _mot_verdict(texte: str) -> str | None:
    if verdict_final.NON_VALIDE in texte:
        return verdict_final.NON_VALIDE
    if verdict_final.VALIDE in texte:
        return verdict_final.VALIDE
    return None


def verifier(racine: Path = RACINE) -> dict:
    L: list[dict] = []
    a_faire: list[str] = []

    def ligne(nom: str, ok: bool, detail: str, mention: str | None = None) -> None:
        L.append({"ligne": nom, "ok": bool(ok), "detail": detail, "mention": mention})

    globale = empreintes.empreinte_globale(racine)
    # 1. portes 1 à 10
    limites = []
    for n in range(1, 11):
        j = _json(racine / "rapports" / "portes" / f"porte_{n}.json") or {}
        ok = j.get("franchie") is True and j.get("empreinte_juges") == globale and j.get("juge") == "outils/porte.py"
        if j.get("limite_atteinte"):
            limites.append(n)
        for m in j.get("mentions") or []:
            if "propriétaire" in m or "MT5" in m:
                a_faire.append(f"étape {n} : {m}")
        ligne(f"Porte de l'étape {n} franchie", ok,
              ("franchie" if j.get("franchie") else "non franchie") + (" par « limite atteinte »" if j.get("limite_atteinte") else "")
              + ("" if j.get("empreinte_juges") == globale else " ; à repasser avec les juges actuels"))
    # 2. épreuves anti-bug
    ex5, mq5 = racine / "mt5" / "ScalpIA.ex5", racine / "mt5" / "ScalpIA.mq5"
    e = _json(racine / "rapports" / "etape9" / "epreuves.json") or {}
    ep = {x.get("nom"): x for x in (e.get("epreuves") or [])}
    for nom in EPREUVES_ANTIBUG:
        x = ep.get(nom) or {}
        res = x.get("resultat")
        if res == PROPRIETAIRE and len(str(x.get("raison") or "")) >= 40:
            a_faire.append(f"épreuve anti-bug « {nom} » : {x.get('raison')}")
            ligne(f"Épreuve anti-bug {nom}", e.get("sha256_ex5") == _sha(ex5), "à faire par le propriétaire", mention=str(x.get("raison")))
        else:
            ligne(f"Épreuve anti-bug {nom}", res == REUSSI and bool(x.get("preuve")) and (racine / x["preuve"]).exists()
                  and e.get("sha256_ex5") == _sha(ex5), f"{res} ; preuve : {x.get('preuve')}")
    # 3. données scellées
    from outils import scelle
    reg = scelle.lire_registre()
    ouv = reg.get("ouvertures") or []
    ligne("Données scellées utilisées une seule fois", reg.get("etat") == "UTILISE" and len(ouv) == 1
          and ouv[0].get("empreinte_bot") == _sha(ex5), f"état {reg.get('etat')}, {len(ouv)} ouverture(s)")
    # 4. verdict
    ep10 = _json(racine / "rapports" / "etape10" / "epreuve_finale.json")
    vj = _json(racine / "rapports" / "etape10" / "verdict.json") or {}
    recalc = verdict_final.calculer_verdict(ep10) if ep10 else {}
    ok_v = bool(ep10) and vj.get("verdict") == recalc.get("verdict") and recalc.get("verdict") is not None
    # le score de l'épreuve doit se recalculer à partir des trades conservés
    if ok_v and ep10.get("trades") and ep10.get("jours"):
        try:
            import numpy as np
            from outils import score
            tr = score.lire_table(racine / ep10["trades"])
            jours = np.array(json.loads((racine / ep10["jours"]).read_text()))
            sc = score.calculer(tr, jours)
            a, b = sc.get("score"), (ep10.get("score") or {}).get("score")
            ok_v = sc.get("verdict") == (ep10.get("score") or {}).get("verdict") and (
                (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= 1e-9 * max(1.0, abs(a))))
        except Exception:  # noqa: BLE001
            ok_v = False
    else:
        ok_v = False
    ligne("Le verdict vient du calcul", ok_v, f"enregistré : {vj.get('verdict')} ; recalculé : {recalc.get('verdict')}")
    if recalc.get("en_attente_du_proprietaire"):
        a_faire.append("refaire l'épreuve finale dans le testeur MT5, connecté au compte démo Fusion (voir docs/A_FAIRE_PAR_MOI.md)")
    # 5. zip
    z = racine / ZIP
    noms: list[str] = []
    verdict_zip = None
    conformes = False
    if z.exists():
        with zipfile.ZipFile(z) as f:
            noms = f.namelist()
            if "VERDICT.md" in noms:
                verdict_zip = _mot_verdict(f.read("VERDICT.md").decode("utf-8", "replace"))
            if "ScalpIA.mq5" in noms and "ScalpIA.ex5" in noms:
                conformes = _sha_octets(f.read("ScalpIA.mq5")) == _sha(mq5) and _sha_octets(f.read("ScalpIA.ex5")) == _sha(ex5)
    manque = [x for x in FICHIERS if x not in noms]
    manque += [x for x in DOSSIERS if not any(n.startswith(x) and n != x for n in noms)]
    manque += [f"preuves : {k}" for k, v in PREUVES.items() if not any(n.startswith(v) and not n.endswith("/") for n in noms)]
    ligne("Zip complet", z.exists() and not manque, f"{ZIP} ; manquant : {manque or 'rien'}")
    ligne("Le zip contient le .mq5 et le .ex5 testés", conformes, "empreintes identiques à mt5/ScalpIA.mq5 et mt5/ScalpIA.ex5" if conformes else "empreintes différentes ou fichiers absents")
    ligne("VERDICT.md dit le verdict calculé", verdict_zip is not None and verdict_zip == recalc.get("verdict"),
          f"VERDICT.md : {verdict_zip} ; calcul : {recalc.get('verdict')}")
    # 6. outils de la vie du bot
    ligne("Outils de suivi présents", (racine / "outils" / "analyser_demo.py").exists() and (racine / "reentrainer").is_dir()
          and (racine / "docs" / "A_FAIRE_PAR_MOI.md").exists(), "outils/analyser_demo.py, reentrainer/, docs/A_FAIRE_PAR_MOI.md")
    # 7. juges
    v = empreintes.verifier(racine)
    ligne("Juges intacts", v["intacts"], f"écarts : {v['ecarts'] or 'aucun'} ; regels notés : {v.get('regels', 0)}")
    tout = all(x["ok"] for x in L)
    partielle = tout and bool(a_faire)
    coherent = (not partielle) or recalc.get("verdict") == verdict_final.NON_VALIDE
    if not coherent:
        ligne("Livraison partielle : le verdict doit être NON VALIDÉ", False, f"verdict : {recalc.get('verdict')}")
    return {"juge": "outils/verifier_livraison.py", "lignes": L, "tout_vrai": bool(tout and coherent), "partielle": bool(partielle and coherent),
            "a_faire_par_le_proprietaire": a_faire, "limites_atteintes": limites, "verdict": recalc.get("verdict")}


def main() -> int:
    r = verifier()
    for x in r["lignes"]:
        print(("[VRAI] " if x["ok"] else "[FAUX] ") + x["ligne"] + " — " + x["detail"])
    if r["limites_atteintes"]:
        print("Étapes passées par « limite atteinte » :", r["limites_atteintes"])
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
