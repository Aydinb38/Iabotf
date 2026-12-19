"""JUGE — la machine à boucles (§5) : elle compte les tours, le temps, les progrès et les échecs à ma place.

Un tour de boucle = une idée, un seul changement, un pari écrit AVANT le test, un verdict clair APRÈS :
    AMÉLIORÉ · RIEN DE MIEUX · BLOQUÉ · PANNE        (une panne ou un test incomplet n'est jamais une réussite)

Règles appliquées par le script (pas par moi) :
  * deux échecs identiques (même étape, même approche) -> la même approche est INTERDITE, sauf si l'on écrit
    ce qui a changé d'important (--changement) ;
  * plus de progrès (les 3 derniers tours de l'étape sont de la même famille, sans amélioration)
    -> une AUTRE FAMILLE d'idées est imposée ;
  * « AMÉLIORÉ » n'est jamais cru sur parole : le script relance LUI-MÊME le juge outils/comparer.py sur la liste
    d'ordres du candidat (--candidat) et sur celle du champion en place, dont il garde l'empreinte ; les scores
    inscrits au journal sont ceux du juge, jamais des nombres tapés à la main. Pour le premier champion d'une étape
    (--premier), il relance le juge du score et exige le verdict OK ;
  * si la comparaison liste des reculs (moins de trades, win rate plus bas, perte maximale plus grande...),
    « AMÉLIORÉ » exige une phrase qui les accepte (--reculs-acceptes) : « garde si le score monte au-delà du bruit
    et que rien d'autre ne recule » (§5), sauf décision écrite, car « le gain du jour tranche » (§2) ;
  * une comparaison que le juge ne peut pas trancher (champion refusé, tables sur des journées différentes) n'est
    jamais une victoire ;
  * chaque tour vit sur sa branche git (exp/eN-tNNN) : gardé -> fusionné ; sinon -> annulé entièrement
    (seuls les rapports et le journal reviennent sur la branche principale) ;
  * tous les essais sont comptés automatiquement, ratés compris (outils/essais.py) : ce compte sert à corriger les
    résultats de l'effet de sélection (outils/stats.py).

Étapes sans liste d'ordres (1, 9, 10, 11 : outils, code de l'EA, épreuve, livraison) : « AMÉLIORÉ » exige un rapport
JSON produit par un juge figé (champ "juge" présent dans outils/empreintes.py) et dont le champ "ok" est vrai.

Commandes :
  python outils/boucle.py ouvrir --etape 3 --idee ORB-1 --famille ouverture --approche "orb 15 min, sortie fixe" \
         --pari "score +2 pb/j" --abandon "si le gain brut ne couvre pas le spread" [--sans-branche "raison"]
  python outils/boucle.py fermer --id 12 --verdict "RIEN DE MIEUX" --rapport rapports/etape3/t012.json --lecon "..." \
         [--candidat rapports/etape3/tables/t012.parquet --periode 2021-01-01 2025-12-01] [--premier] \
         [--reculs-acceptes "moins de trades, mais ..."]
  python outils/boucle.py etat [--etape 3]
  python outils/boucle.py compte
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
DOSSIER = RACINE / "rapports" / "boucles"
JOURNAL = DOSSIER / "journal.jsonl"
ETAT = DOSSIER / "etat.json"
VERDICTS = ("AMÉLIORÉ", "RIEN DE MIEUX", "BLOQUÉ", "PANNE")
ECHECS = ("RIEN DE MIEUX", "BLOQUÉ")
MAX_ECHECS_IDENTIQUES = 2
TOURS_SANS_PROGRES = 3
ETAPES_SANS_SCORE = (1, 9, 10, 11)


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norme(txt: str) -> str:
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _verdict(txt: str) -> str:
    n = _norme(txt)
    for v in VERDICTS:
        if _norme(v) == n or _norme(v).split()[0] == n.split()[0]:
            return v
    raise SystemExit(f"verdict inconnu : {txt!r} (attendu : {', '.join(VERDICTS)})")


def lire_journal() -> list[dict]:
    if not JOURNAL.exists():
        return []
    return [json.loads(x) for x in JOURNAL.read_text(encoding="utf-8").splitlines() if x.strip()]


def _ecrire_journal(tours: list[dict]) -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    JOURNAL.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tours), encoding="utf-8")


def lire_etat() -> dict:
    if ETAT.exists():
        return json.loads(ETAT.read_text(encoding="utf-8"))
    return {"champions": {}}


def _ecrire_etat(e: dict) -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    ETAT.write_text(json.dumps(e, indent=1, ensure_ascii=False), encoding="utf-8")


def _git(*args: str, verifier: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=RACINE, capture_output=True, text=True)
    if verifier and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} a échoué : {r.stderr.strip()}")
    return r.stdout.strip()


def _clos(tours: list[dict], etape: int | None = None) -> list[dict]:
    return [t for t in tours if t.get("verdict") and (etape is None or t["etape"] == etape)]


def controles_ouverture(tours: list[dict], etape: int, famille: str, approche: str, changement: str | None) -> list[str]:
    """Renvoie la liste des refus (vide si le tour peut s'ouvrir)."""
    refus = []
    clos = _clos(tours, etape)
    identiques = [t for t in clos if _norme(t["approche"]) == _norme(approche) and t["verdict"] in ECHECS]
    if len(identiques) >= MAX_ECHECS_IDENTIQUES and not changement:
        refus.append(f"approche interdite : déjà {len(identiques)} échecs identiques "
                     f"(tours {[t['id'] for t in identiques]}). Changer d'approche, ou préciser --changement.")
    utiles = [t for t in clos if t["verdict"] != "PANNE"]
    derniers = utiles[-TOURS_SANS_PROGRES:]
    if len(derniers) == TOURS_SANS_PROGRES and all(_norme(t["famille"]) == _norme(famille) for t in derniers) \
            and all(t["verdict"] != "AMÉLIORÉ" for t in derniers):
        refus.append(f"plus de progrès dans la famille « {famille} » ({TOURS_SANS_PROGRES} tours sans amélioration) : "
                     f"une autre famille d'idées est imposée.")
    return refus


def cmd_ouvrir(a) -> int:
    tours = lire_journal()
    refus = controles_ouverture(tours, a.etape, a.famille, a.approche, a.changement)
    if refus:
        for r in refus:
            print("REFUS :", r)
        return 4
    if not a.pari or not a.abandon:
        print("REFUS : le pari (--pari) et la condition d'abandon (--abandon) s'écrivent avant le test.")
        return 4
    nid = 1 + max([t["id"] for t in tours], default=0)
    branche = None
    principale = None
    if not a.sans_branche:
        principale = _git("rev-parse", "--abbrev-ref", "HEAD")
        if principale.startswith("exp/"):
            print(f"REFUS : un tour est déjà en cours sur la branche {principale} ; fermez-le d'abord.")
            return 4
        branche = f"exp/e{a.etape}-t{nid:03d}"
        _git("checkout", "-q", "-b", branche)
    tour = {"id": nid, "etape": a.etape, "idee": a.idee, "famille": a.famille, "approche": a.approche,
            "pari": a.pari, "abandon_si": a.abandon, "changement": a.changement, "debut": _maintenant(),
            "branche": branche, "branche_principale": principale, "sans_branche": a.sans_branche,
            "verdict": None}
    tours.append(tour)
    _ecrire_journal(tours)
    print(f"TOUR {nid} OUVERT (étape {a.etape}, famille « {a.famille} »)" + (f" sur la branche {branche}" if branche else ""))
    return 0


def _duree_s(debut: str, fin: str) -> int:
    f = "%Y-%m-%dT%H:%M:%SZ"
    return int((_dt.datetime.strptime(fin, f) - _dt.datetime.strptime(debut, f)).total_seconds())


def _sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def _periode(a, champion: dict | None):
    """Période du juge : celle donnée à la commande, sinon celle du champion en place."""
    if getattr(a, "periodes", None):
        return [list(x) for x in json.loads((RACINE / a.periodes).read_text(encoding="utf-8"))]
    if getattr(a, "periode", None) and a.periode[0] and a.periode[1]:
        return [a.periode[0], a.periode[1]]
    return champion.get("periode") if champion else None


def _vers_periode(p):
    """Forme attendue par outils/score.py : une paire (début, fin) ou une liste de paires."""
    if p and isinstance(p[0], str):
        return (p[0], p[1])
    return [tuple(x) for x in p]


def _preuve_sans_score(rapport: str | None) -> str | None:
    """Étapes sans liste d'ordres : le rapport doit venir d'un juge figé et dire "ok": true. Renvoie le refus, ou None."""
    from outils import empreintes
    if not rapport or not (RACINE / rapport).exists():
        return "un rapport JSON produit par un juge figé est exigé (--rapport)"
    try:
        r = json.loads((RACINE / rapport).read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return "le rapport n'est pas un fichier JSON lisible"
    if not isinstance(r, dict) or r.get("juge") not in empreintes.JUGES:
        return f"le rapport ne vient pas d'un juge figé (champ juge : {r.get('juge') if isinstance(r, dict) else None!r})"
    if r.get("ok") is not True:
        return "le rapport du juge ne dit pas « ok »"
    return None


def _juger_candidat(a, tour: dict, etat: dict, v: str) -> tuple[str | None, dict]:
    """Relance les juges sur la liste d'ordres du candidat. Renvoie (refus ou None, ce qui est inscrit au journal)."""
    from outils import comparer, essais, score
    cle = str(tour["etape"])
    champion = etat["champions"].get(cle)
    infos: dict = {}
    if not a.candidat:
        if v == "AMÉLIORÉ":
            return "« AMÉLIORÉ » exige la liste d'ordres du candidat (--candidat) : le juge est relancé par la machine.", infos
        return None, infos
    chemin = RACINE / a.candidat
    if not chemin.exists():
        return f"liste d'ordres introuvable ({a.candidat}).", infos
    periode = _periode(a, champion)
    if not periode:
        return "période absente (--periode DÉBUT FIN ou --periodes fichier.json).", infos
    tr_c = score.lire_table(chemin)
    infos.update({"candidat": a.candidat, "sha256_candidat": _sha256(chemin), "periode": periode})
    if champion is None:
        sc = score.calculer(tr_c, _vers_periode(periode))
        essais.noter(tour["etape"], f"boucle tour {tour['id']} (premier champion)", 1, sharpes=sc.get("sharpe_jour"),
                     jours=sc.get("n_jours"), empreinte=score.empreinte_table(tr_c), genre="score")
        infos.update({"score_avant": None, "score_apres": sc.get("score"), "verdict_du_juge": sc.get("verdict"),
                      "raisons_du_juge": sc.get("raisons", []), "empreinte_table": score.empreinte_table(tr_c)})
        if v == "AMÉLIORÉ":
            if not a.premier:
                return "aucun champion pour cette étape : le premier se déclare avec --premier.", infos
            if sc.get("verdict") != "OK":
                return f"le juge du score refuse le premier champion ({sc.get('verdict')} : {sc.get('raisons', [])[:2]}).", infos
        return None, infos
    if a.premier:
        return "--premier alors qu'un champion existe déjà pour cette étape.", infos
    ch_h = RACINE / champion["table"]
    if not ch_h.exists() or _sha256(ch_h) != champion["sha256"]:
        return f"la liste d'ordres du champion ({champion['table']}) est absente ou a changé depuis son couronnement.", infos
    tr_h = score.lire_table(ch_h)
    ref = champion.get("reference") or {}
    tr_r = None
    if ref.get("table") and ref["table"] != champion["table"]:
        ch_r = RACINE / ref["table"]
        if not ch_r.exists() or _sha256(ch_r) != ref.get("sha256"):
            return f"la liste d'ordres du champion de référence ({ref['table']}) est absente ou a changé.", infos
        tr_r = score.lire_table(ch_r)
    res = comparer.comparer(tr_c, tr_h, _vers_periode(periode), tour["etape"], tr_reference=tr_r)
    res["entrees"] = {"candidat": a.candidat, "champion": champion["table"], "periode": periode,
                      "sha256_candidat": infos["sha256_candidat"], "sha256_champion": champion["sha256"]}
    sortie = DOSSIER / "comparaisons" / f"t{tour['id']:03d}.json"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    infos.update({"comparaison": str(sortie.relative_to(RACINE)), "decision_du_juge": res.get("decision"),
                  "raison_du_juge": res.get("raison"), "par_departage": bool(res.get("par_departage")),
                  "score_avant": (res.get("champion") or {}).get("score"), "score_apres": (res.get("candidat") or {}).get("score"),
                  "reculs": res.get("reculs", []), "empreinte_table": (res.get("candidat") or {}).get("empreinte_table")})
    if v == "AMÉLIORÉ":
        if res.get("decision") != "candidat":
            return f"le juge ne donne pas le candidat gagnant (décision : {res.get('decision')!r} — {res.get('raison')}).", infos
        if res.get("reculs") and not (a.reculs_acceptes and len(a.reculs_acceptes.strip()) >= 20):
            noms = ", ".join(x["mesure"] for x in res["reculs"])
            return f"le score monte mais d'autres mesures reculent ({noms}) : écrire pourquoi c'est accepté (--reculs-acceptes).", infos
    elif res.get("decision") == "candidat":
        print(f"NOTE : le juge donnait le candidat gagnant ({res.get('raison')}), mais le tour est fermé « {v} ».")
    return None, infos


def cmd_fermer(a) -> int:
    from outils import essais
    tours = lire_journal()
    cible = [t for t in tours if t["id"] == a.id]
    if not cible:
        print(f"REFUS : tour {a.id} inconnu.")
        return 4
    tour = cible[0]
    if tour.get("verdict"):
        print(f"REFUS : tour {a.id} déjà fermé ({tour['verdict']}).")
        return 4
    v = _verdict(a.verdict)
    etat = lire_etat()
    cle = str(tour["etape"])
    if a.rapport and not (RACINE / a.rapport).exists():
        print(f"REFUS : rapport introuvable ({a.rapport}). Chaque chiffre vient d'un test réellement exécuté.")
        return 4
    if v != "PANNE" and not a.rapport:
        print("REFUS : un verdict autre que PANNE exige le chemin du rapport (--rapport).")
        return 4
    infos: dict = {}
    if tour["etape"] in ETAPES_SANS_SCORE:
        if v == "AMÉLIORÉ":
            refus = _preuve_sans_score(a.rapport)
            if refus:
                print("REFUS : « AMÉLIORÉ » à une étape sans liste d'ordres : " + refus + ".")
                return 4
    elif v != "PANNE":
        refus, infos = _juger_candidat(a, tour, etat, v)
        if refus:
            print("REFUS : " + refus)
            return 4
    fin = _maintenant()
    comptes = essais.compte(tour["etape"], depuis=tour["debut"])
    tour.update({"fin": fin, "duree_s": _duree_s(tour["debut"], fin), "verdict": v,
                 "score_avant": infos.get("score_avant"), "score_apres": infos.get("score_apres"), "rapport": a.rapport,
                 "comparaison": infos.get("comparaison"), "candidat": infos.get("candidat"),
                 "par_departage": bool(infos.get("par_departage")), "reculs": infos.get("reculs", []),
                 "reculs_acceptes": a.reculs_acceptes if v == "AMÉLIORÉ" else None,
                 "lecon": a.lecon, "essais": int(comptes["n_essais"]), "idees_nees": a.idees_nees})
    # --- git : garder (fusion) ou annuler entièrement (seuls rapports et journal reviennent)
    if tour.get("branche"):
        courant = _git("rev-parse", "--abbrev-ref", "HEAD")
        if courant != tour["branche"]:
            print(f"REFUS : la branche courante est {courant}, pas {tour['branche']}.")
            return 4
        _ecrire_journal(tours)
        _git("add", "-A")
        _git("commit", "-q", "--allow-empty", "-m", f"exp t{tour['id']:03d} (etape {tour['etape']}) : {v} - {tour['idee']}")
        _git("checkout", "-q", tour["branche_principale"])
        if v == "AMÉLIORÉ":
            _git("merge", "-q", "--no-ff", tour["branche"], "-m", f"Tour {tour['id']} gardé : {tour['idee']} ({v})")
        else:
            # annulation complète du changement ; on ne rapporte que les rapports et la mémoire des idées
            for chemin in ("rapports", "docs/IDEES.md"):
                _git("checkout", tour["branche"], "--", chemin, verifier=False)
            _ecrire_journal(tours)
            _git("add", "-A", "rapports", "docs/IDEES.md", verifier=False)
            _git("commit", "-q", "--allow-empty", "-m", f"Tour {tour['id']} annulé ({v}) : {tour['idee']} - rapports conservés")
    else:
        _ecrire_journal(tours)
    if v == "AMÉLIORÉ":
        ancien = etat["champions"].get(cle) or {}
        nouveau = {"tour": tour["id"], "score": infos.get("score_apres"), "rapport": a.rapport, "quand": fin,
                   "idee": tour["idee"], "table": infos.get("candidat"), "sha256": infos.get("sha256_candidat"),
                   "empreinte_table": infos.get("empreinte_table"), "periode": infos.get("periode"),
                   "par_departage": bool(infos.get("par_departage"))}
        if infos.get("par_departage") and ancien.get("reference"):
            nouveau["reference"] = ancien["reference"]          # une victoire au départage ne déplace pas la référence du score
        else:
            nouveau["reference"] = {"tour": tour["id"], "score": infos.get("score_apres"), "table": infos.get("candidat"),
                                    "sha256": infos.get("sha256_candidat")}
        etat["champions"][cle] = nouveau
        _ecrire_etat(etat)
    print(f"TOUR {tour['id']} FERMÉ : {v} (durée {tour['duree_s']} s, essais comptés pendant le tour : {tour['essais']})")
    return 0


def resume(etape: int | None = None) -> dict:
    tours = lire_journal()
    clos = _clos(tours, etape)
    par_verdict = {v: sum(1 for t in clos if t["verdict"] == v) for v in VERDICTS}
    echecs: dict[str, int] = {}
    for t in clos:
        if t["verdict"] in ECHECS:
            k = f"e{t['etape']}:{_norme(t['approche'])}"
            echecs[k] = echecs.get(k, 0) + 1
    interdites = sorted(k for k, n in echecs.items() if n >= MAX_ECHECS_IDENTIQUES)
    familles = sorted({t["famille"] for t in clos if t["verdict"] != "PANNE"})
    utiles = [t for t in clos if t["verdict"] != "PANNE"]
    derniers = utiles[-TOURS_SANS_PROGRES:]
    sans_progres = 0
    for t in reversed(utiles):
        if t["verdict"] == "AMÉLIORÉ":
            break
        sans_progres += 1
    return {
        "etape": etape, "tours_ouverts": [t["id"] for t in tours if not t.get("verdict") and (etape is None or t["etape"] == etape)],
        "tours_fermes": len(clos), "par_verdict": par_verdict, "temps_total_s": sum(t.get("duree_s", 0) for t in clos),
        "essais_comptes": compte_essais()["n_essais"], "familles": familles,
        "approches_interdites": interdites, "tours_depuis_dernier_progres": sans_progres,
        "familles_des_derniers_tours": [t["famille"] for t in derniers],
        "dernier_progres": next((t["id"] for t in reversed(utiles) if t["verdict"] == "AMÉLIORÉ"), None),
        "champions": lire_etat()["champions"],
    }


def compte_essais() -> dict:
    """Nombre total d'essais (toutes étapes), variance des Sharpe journaliers enregistrés et nombre de journées des
    essais : entrées du Deflated Sharpe. Tout vient du compteur automatique (outils/essais.py) ; chaque regard sur
    la zone de contrôle compte pour un essai de plus."""
    from outils import essais, scelle
    c = essais.compte()
    regards = len(scelle.lire_registre().get("regards_controle", []))
    return {"n_essais": int(c["n_essais"] + regards), "n_tours": len(_clos(lire_journal())), "regards_controle": regards,
            "n_variantes": c["n_variantes"], "n_comparaisons": c["n_comparaisons"], "n_scores": c["n_scores"],
            "variance_sharpes": c["variance_sharpes"], "n_sharpes": c["n_sharpes"], "jours_des_essais": c["jours_des_essais"]}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    o = sp.add_parser("ouvrir")
    o.add_argument("--etape", type=int, required=True)
    o.add_argument("--idee", required=True)
    o.add_argument("--famille", required=True)
    o.add_argument("--approche", required=True)
    o.add_argument("--pari", required=True)
    o.add_argument("--abandon", required=True)
    o.add_argument("--changement", default=None, help="ce qui a changé d'important si l'approche a déjà échoué deux fois")
    o.add_argument("--sans-branche", default=None, help="raison pour laquelle ce tour n'a pas de branche git (ex. mesure sans changement de code)")
    f = sp.add_parser("fermer")
    f.add_argument("--id", type=int, required=True)
    f.add_argument("--verdict", required=True)
    f.add_argument("--rapport", default=None)
    f.add_argument("--candidat", default=None, help="liste d'ordres du candidat (.parquet ou .csv) : les juges sont relancés dessus")
    f.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=None, help="période jugée (fin exclue)")
    f.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    f.add_argument("--lecon", required=True)
    f.add_argument("--reculs-acceptes", default=None, help="phrase qui accepte les reculs listés par le juge")
    f.add_argument("--idees-nees", default=None)
    f.add_argument("--premier", action="store_true", help="premier champion de l'étape (aucune comparaison possible)")
    e = sp.add_parser("etat")
    e.add_argument("--etape", type=int, default=None)
    sp.add_parser("compte")
    a = p.parse_args()
    if a.cmd == "ouvrir":
        return cmd_ouvrir(a)
    if a.cmd == "fermer":
        return cmd_fermer(a)
    if a.cmd == "etat":
        print(json.dumps(resume(a.etape), indent=1, ensure_ascii=False))
        return 0
    print(json.dumps(compte_essais(), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
