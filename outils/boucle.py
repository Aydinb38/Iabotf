"""JUGE — la machine à boucles (§5) : elle compte les tours, le temps, les progrès et les échecs à ma place.

Un tour de boucle = une idée, un seul changement, un pari écrit AVANT le test, un verdict clair APRÈS :
    AMÉLIORÉ · RIEN DE MIEUX · BLOQUÉ · PANNE        (une panne ou un test incomplet n'est jamais une réussite)

Règles appliquées par le script (pas par moi) :
  * deux échecs identiques (même étape, même approche) -> la même approche est INTERDITE, sauf si l'on écrit
    ce qui a changé d'important (--changement) ;
  * plus de progrès (les 3 derniers tours de l'étape sont de la même famille, sans amélioration)
    -> une AUTRE FAMILLE d'idées est imposée ;
  * « AMÉLIORÉ » n'est accepté qu'avec un fichier de comparaison produit par le juge outils/comparer.py
    (score au-delà du bruit, ou règle de départage du §3), ou pour le tout premier champion d'une étape ;
  * chaque tour vit sur sa branche git (exp/eN-tNNN) : gardé -> fusionné ; sinon -> annulé entièrement
    (seuls les rapports et le journal reviennent sur la branche principale) ;
  * tous les essais sont comptés, ratés compris (--essais = nombre de variantes mesurées pendant le tour) :
    ce compte sert à corriger les résultats de l'effet de sélection (outils/stats.py, Deflated Sharpe Ratio).

Commandes :
  python outils/boucle.py ouvrir --etape 3 --idee ORB-1 --famille ouverture --approche "orb 15 min, sortie fixe" \
         --pari "score +2 pb/j" --abandon "si le gain brut ne couvre pas le spread" [--sans-branche "raison"]
  python outils/boucle.py fermer --id 12 --verdict "RIEN DE MIEUX" --score-avant 1.2 --score-apres 0.9 \
         --rapport rapports/etape3/t012.json --lecon "..." [--comparaison rapports/etape3/t012_cmp.json] [--essais 8] [--sharpe 0.04]
  python outils/boucle.py etat [--etape 3]
  python outils/boucle.py compte
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "rapports" / "boucles"
JOURNAL = DOSSIER / "journal.jsonl"
ETAT = DOSSIER / "etat.json"
VERDICTS = ("AMÉLIORÉ", "RIEN DE MIEUX", "BLOQUÉ", "PANNE")
ECHECS = ("RIEN DE MIEUX", "BLOQUÉ")
MAX_ECHECS_IDENTIQUES = 2
TOURS_SANS_PROGRES = 3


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


def cmd_fermer(a) -> int:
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
    if v == "AMÉLIORÉ":
        champion = etat["champions"].get(cle)
        if champion is not None or not a.premier:
            if not a.comparaison:
                print("REFUS : « AMÉLIORÉ » exige le fichier de comparaison du juge (outils/comparer.py), "
                      "ou --premier s'il n'y a pas encore de champion pour cette étape.")
                return 4
            cmp_ = json.loads((RACINE / a.comparaison).read_text(encoding="utf-8"))
            if cmp_.get("juge") != "outils/comparer.py" or cmp_.get("decision") != "candidat":
                print("REFUS : la comparaison du juge ne donne pas le candidat gagnant "
                      f"(décision : {cmp_.get('decision')!r}).")
                return 4
        if a.premier and champion is not None:
            print("REFUS : --premier alors qu'un champion existe déjà pour cette étape.")
            return 4
    if a.rapport and not (RACINE / a.rapport).exists():
        print(f"REFUS : rapport introuvable ({a.rapport}). Chaque chiffre vient d'un test réellement exécuté.")
        return 4
    if v != "PANNE" and not a.rapport:
        print("REFUS : un verdict autre que PANNE exige le chemin du rapport (--rapport).")
        return 4
    fin = _maintenant()
    tour.update({"fin": fin, "duree_s": _duree_s(tour["debut"], fin), "verdict": v,
                 "score_avant": a.score_avant, "score_apres": a.score_apres, "rapport": a.rapport,
                 "comparaison": a.comparaison, "lecon": a.lecon, "essais": max(1, a.essais),
                 "sharpe_jour": a.sharpe, "idees_nees": a.idees_nees})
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
        etat["champions"][cle] = {"tour": tour["id"], "score": a.score_apres, "rapport": a.rapport, "quand": fin,
                                  "idee": tour["idee"]}
        _ecrire_etat(etat)
    print(f"TOUR {tour['id']} FERMÉ : {v} (durée {tour['duree_s']} s, essais comptés : {tour['essais']})")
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
        "essais_comptes": sum(t.get("essais", 1) for t in clos), "familles": familles,
        "approches_interdites": interdites, "tours_depuis_dernier_progres": sans_progres,
        "familles_des_derniers_tours": [t["famille"] for t in derniers],
        "dernier_progres": next((t["id"] for t in reversed(utiles) if t["verdict"] == "AMÉLIORÉ"), None),
        "champions": lire_etat()["champions"],
    }


def compte_essais() -> dict:
    """Nombre total d'essais (toutes étapes) et variance des Sharpe journaliers enregistrés : entrées du Deflated Sharpe."""
    clos = _clos(lire_journal())
    n = sum(t.get("essais", 1) for t in clos)
    sh = [t["sharpe_jour"] for t in clos if t.get("sharpe_jour") is not None]
    var = None
    if len(sh) >= 3:
        m = sum(sh) / len(sh)
        var = sum((x - m) ** 2 for x in sh) / (len(sh) - 1)
    try:
        sys.path.insert(0, str(RACINE))
        from outils import scelle
        regards = len(scelle.lire_registre().get("regards_controle", []))
    except Exception:
        regards = 0
    return {"n_essais": n + regards, "n_tours": len(clos), "regards_controle": regards,
            "variance_sharpes": var, "n_sharpes": len(sh)}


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
    f.add_argument("--score-avant", type=float, default=None)
    f.add_argument("--score-apres", type=float, default=None)
    f.add_argument("--rapport", default=None)
    f.add_argument("--comparaison", default=None)
    f.add_argument("--lecon", required=True)
    f.add_argument("--essais", type=int, default=1)
    f.add_argument("--sharpe", type=float, default=None)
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
