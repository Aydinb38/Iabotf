"""Un tour de la machine à boucles pour l'étape 2, en une commande : une variante du banc, un pari, un verdict du juge.

    python3 -m labo.banc.tour_etape2 --pari pari.json --variante ia_direction --indices tous --protocoles long court
    python3 -m labo.banc.tour_etape2 --reprendre 7 --pari pari.json --variante ia_direction --indices tous --protocoles long court

Le PARI est écrit avant la mesure, dans un fichier JSON (ou par les options du même nom, qui l'emportent) :
    {"idee": "B-03", "famille": "ia direction", "approche": "arbres boostés, avantage de direction",
     "pari": "score positif sur au moins un indice", "abandon": "aucun indice au-dessus de zéro",
     "changement": null, "reculs_acceptes": null}
`changement` : ce qui a changé d'important si l'approche a déjà échoué. `reculs_acceptes` : phrase qui accepte d'avance les
reculs que le juge listerait (moins de trades, etc.) ; sans elle, un gagnant qui recule ailleurs laisse le tour ouvert.

Déroulement (aucun journal n'est écrit ici : tout passe par outils/boucle.py, outils/essais.py et outils/comparer.py) :
  1. contrôles avant l'ouverture : variante lisible, mois du jeu présents, protocole du champion parmi ceux demandés ;
  2. `boucle ouvrir` (sans branche : une variante est un fichier de réglages, enregistré dans git AVANT le tour) ;
  3. banc de la variante sur chaque indice et chaque protocole ; aussitôt après chacun, TOUS les réglages de sa grille sont
     inscrits au compteur (`essais.noter`), ratés et pannes compris ;
  4. liste d'ordres officielle du meilleur indice sur le protocole jugé : celui du champion en place, sinon « long » s'il est
     demandé. Le meilleur : plus haut score du tri parmi les indices qui ont des trades, puis trades gagnants par jour ;
  5. comparaison avec le champion par le juge, sur les journées du champion ;
  6. `boucle fermer`, avec le verdict qui découle du juge et de rien d'autre :
        aucun champion et liste acceptée ........ POINT DE DÉPART
        le juge donne le candidat gagnant ....... AMÉLIORÉ
        le juge garde le champion ............... RIEN DE MIEUX (aucun ordre à présenter, ou liste déjà jugée : pareil)
        liste refusée, comparaison impossible ... BLOQUÉ
        une erreur pendant le tour .............. PANNE
  7. rapport rapports/etape2/tours/<id>.json.

Un tour coupé (machine arrêtée) reste ouvert : --reprendre ID le continue. Les bancs déjà finis avec la même variante, le même
code et les mêmes juges ne sont pas refaits, et leurs essais ne sont pas comptés deux fois.
Le protocole « essai » est refusé hors d'un bac à sable : ses chiffres ne servent à aucune décision.
Code retour : 0 si le tour est fermé par un verdict du juge, 1 en cas de panne, 4 si un juge refuse (tour non ouvert ou laissé ouvert).
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import sys
import traceback
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo.banc import etape2  # noqa: E402
from outils import boucle, comparer, empreintes, essais, score  # noqa: E402

ETAPE = 2
CHAMPS_DU_PARI = ("idee", "famille", "approche", "pari", "abandon")
FACULTATIFS_DU_PARI = ("changement", "reculs_acceptes")
VRAI_JOURNAL = RACINE / "rapports" / "boucles" / "journal.jsonl"
SANS_BRANCHE = "tour de banc : une variante est un fichier de réglages déjà enregistré, aucun code ne change pendant le tour"


class Refus(Exception):
    """Un juge ou un contrôle refuse : rien n'est inventé à la place."""


def lire_pari(fichier: str | None, options: dict) -> dict:
    """Pari complet, du fichier puis des options ; Refus s'il manque un champ (il s'écrit AVANT la mesure)."""
    p = json.loads(Path(fichier).read_text(encoding="utf-8")) if fichier else {}
    if not isinstance(p, dict) or set(p) - {*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI}:
        raise Refus(f"pari mal formé : champs attendus {[*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI]}")
    p |= {k: x for k, x in options.items() if x is not None}
    vides = [k for k in CHAMPS_DU_PARI if not isinstance(p.get(k), str) or not p[k].strip()]
    if vides:
        raise Refus(f"pari incomplet, à écrire avant la mesure : {vides}")
    return {k: p.get(k) for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI)}


def _boucle(commande, **args) -> tuple[int, str]:
    """Appelle une commande de la machine à boucles ; rend (code, ce qu'elle a dit)."""
    dit = io.StringIO()
    with contextlib.redirect_stdout(dit):
        code = commande(argparse.Namespace(**args))
    print(dit.getvalue(), end="", flush=True)
    return code, dit.getvalue().strip()


def _fermer(tour: int, verdict: str, rapport: Path, lecon: str, **plus) -> tuple[int, str]:
    args = {"candidat": None, "periode": None, "periodes": None, "reculs_acceptes": None, "sans_candidat": None, "regard_controle": None,
            "changements_etrangers": None, "idees_nees": None, "premier": verdict == boucle.DEPART} | plus
    return _boucle(boucle.cmd_fermer, id=tour, verdict=verdict, rapport=str(rapport.relative_to(boucle.RACINE)), lecon=lecon, **args)


def protocole_du_champion(champion: dict | None, protocoles: list[str], indices: list[str]) -> str:
    """Protocole jugé : les journées du champion en place, sinon « long » s'il est demandé pour un des indices."""
    possibles = [p for p in protocoles if any(p in _protocoles(s, [p]) for s in indices)]
    if not possibles:
        raise Refus(f"aucun des indices demandés n'a de données pour les protocoles {protocoles}")
    if champion is None:
        return "long" if "long" in possibles else possibles[0]
    jours = list(score.journees(boucle._vers_periode(champion["periode"])))
    for p in possibles:
        sym = next(s for s in indices if _protocoles(s, [p]))
        if list(score.journees(etape2.periode_du_juge(sym, p))) == jours:
            return p
    raise Refus(f"le champion en place est jugé sur {champion['periode']} : aucun protocole demandé ({protocoles}) ne couvre ces journées")


def _protocoles(sym: str, demandes: list[str]) -> list[str]:
    return [p for p in demandes if p == "essai" or p in etape2.protocoles(sym)]


def _noter_grille(tour: int, sym: str, protocole: str, v: dict, n: int, res: dict | None) -> dict:
    """Inscrit toute la grille d'un banc. Même variante, même code, mêmes décisions : même empreinte, compté une seule fois."""
    if res is None:
        return essais.noter(ETAPE, f"banc {v['nom']} {sym} {protocole} (panne)", n, tour=tour)
    empreinte = hashlib.sha256("|".join((res["sha256_variante"], res["sha256_code"], sym, protocole, res["sha256_proposees"])).encode()).hexdigest()
    return essais.noter(ETAPE, f"banc {v['nom']} {sym} {protocole}", n, sharpes=res["sharpes_des_reglages"],
                        jours=res["hors_echantillon"]["n_jours"] or None, empreinte=empreinte, tour=tour)


def taille_de_grille(v: dict) -> int:
    """Nombre de réglages que la variante essaie sur un indice et un protocole."""
    if v["genre"] == "ia":
        return len(v["trades"]) * len(v["quantiles"])
    return len(v["trades"]) * len(v.get("filtres", etape2.signaux.FILTRES)) * etape2.nombre_de_regles()


def _banc_deja_fait(sym: str, protocole: str, v: dict) -> dict | None:
    """Rapport d'un banc fini avant une coupure, s'il vient de la même variante, du même code et des mêmes juges."""
    ch = etape2.chemins(v["nom"], sym, protocole)
    res = etape2._lire(ch["rapport"])
    memes = res and res.get("sha256_variante") == etape2.empreinte_variante(v) and res.get("sha256_code") == etape2.empreinte_du_code() \
        and res.get("empreinte_juges") == empreintes.empreinte_globale() and ch["proposees"].is_file()
    return res if memes and etape2._sha256(ch["proposees"]) == res["sha256_proposees"] else None


def meilleur_indice(resultats: list[dict], protocole: str) -> dict | None:
    """Meilleur indice du tri sur le protocole jugé, parmi ceux qui ont des trades (None s'il n'y en a aucun)."""
    x = [r for r in resultats if r["protocole"] == protocole and r["trades"]]
    return max(x, key=lambda r: (-1e18 if r["score_du_tri_pb"] is None else r["score_du_tri_pb"], r["gagnants_par_jour"]), default=None)


def _deja_jugee(empreinte: str, tour: int) -> str | None:
    """Raison de ne pas présenter la liste : elle a déjà été jugée dans un autre tour (même règle que la machine à boucles, qui
    accepte seulement une gagnante jamais couronnée)."""
    tours = boucle.lire_journal()
    vus = sorted((x["quand"], t["id"], x["decision"]) for t in tours if t["id"] != tour for x in t.get("jugements") or []
                 if x["empreinte"] == empreinte and x["decision"] not in ("indeterminee", "notee"))
    if not vus or (vus[-1][2] == "candidat" and empreinte not in boucle._couronnees(tours)):
        return None
    return f"la liste d'ordres du meilleur indice a déjà été jugée au tour {vus[-1][1]} (même empreinte)"


def juger(tour: int, off: dict, champion: dict | None) -> tuple[str, dict]:
    """Verdict qui découle du juge pour la liste officielle `off` ; rend (verdict, ce que le juge a dit)."""
    if champion is None:
        s = off["score"]
        return (boucle.DEPART if s["verdict"] == "OK" else "BLOQUÉ"), {"juge": "outils/score.py", "verdict": s["verdict"], "raisons": s.get("raisons", [])}
    candidat = score.lire_table(boucle.RACINE / off["table"])
    tr_h, tr_r = boucle._liste_du_champion(champion)
    res = comparer.comparer(candidat, tr_h, boucle._vers_periode(champion["periode"]), ETAPE, tr_reference=tr_r,
                            score_officiel=champion["score"], tour=tour)
    if off["score"]["verdict"] != "OK" or res["decision"] == "indeterminee":
        return "BLOQUÉ", res
    return ("AMÉLIORÉ" if res["decision"] == "candidat" else "RIEN DE MIEUX"), res


def _lecon(verdict: str, mieux: dict | None, off: dict | None, dit: dict | None) -> str:
    if mieux is None:
        return "Aucun indice n'a donné un seul ordre : aucun réglage de la grille n'a une borne prudente positive avant les journées de test."
    s = off["score"]
    chiffres = f"score {s['score']:.3f} pb/j, {s['trades_par_jour']:.2f} trades/j, win rate {100 * s['win_rate']:.1f} %, équilibre {100 * s['win_rate_equilibre']:.1f} %" \
        if s.get("score") is not None else f"liste {s['verdict']} : {'; '.join(s.get('raisons') or [])[:200]}"
    raison = (dit or {}).get("raison")
    return f"{verdict} - meilleur indice {off['fusion']} ({off['protocole']}) : {chiffres}." + (f" Juge : {raison}." if raison else "")


def _controles(v: dict, indices: list[str], protocoles: list[str]) -> tuple[list[tuple[str, str]], dict | None, str]:
    """Tout ce qui se vérifie avant d'ouvrir un tour : (bancs à faire, champion en place, protocole jugé)."""
    inconnus = [s for s in indices if s not in etape2.symboles()]
    if inconnus or not indices:
        raise Refus(f"indices inconnus : {inconnus} (connus : {etape2.symboles()})")
    if "essai" in protocoles and boucle.JOURNAL.resolve() == VRAI_JOURNAL.resolve():
        raise Refus("le protocole « essai » ne sert qu'à la mise au point : ses chiffres n'entrent pas dans les vrais journaux")
    champion = boucle.champion_de_depart(boucle.lire_etat(), ETAPE)[0]
    juge = protocole_du_champion(champion, protocoles, indices)
    bancs = [(s, p) for s in indices for p in _protocoles(s, protocoles)]
    trous = {f"{s} {p}": m for s, p in bancs if (m := etape2.mois_manquants(s, p))}
    if trous:
        raise Refus("mois du jeu de données pas encore construits : " + " ; ".join(f"{k} ({len(m)} mois, ex. {m[0]})" for k, m in trous.items()))
    essais.lire()
    return bancs, champion, juge


def _ouvrir(pari: dict) -> int:
    code, dit = _boucle(boucle.cmd_ouvrir, etape=ETAPE, sans_branche=SANS_BRANCHE, **{k: pari[k] for k in (*CHAMPS_DU_PARI, "changement")})
    if code:
        raise Refus(f"tour non ouvert : {dit}")
    return boucle.lire_journal()[-1]["id"]


def chemin_rapport(tour: int) -> Path:
    return etape2.DOSSIER / "tours" / f"{tour}.json"


def _reprendre(tour: int, v: dict) -> None:
    """Vérifie qu'un tour coupé est bien celui de cette variante et qu'il est encore ouvert."""
    t = next((t for t in boucle.lire_journal() if t["id"] == tour), None)
    avant = etape2._lire(chemin_rapport(tour)) or {}
    if t is None or t.get("verdict") or t["etape"] != ETAPE:
        raise Refus(f"le tour {tour} n'est pas un tour ouvert de l'étape {ETAPE}")
    if avant.get("sha256_variante") != etape2.empreinte_variante(v):
        raise Refus(f"le tour {tour} n'a pas été ouvert avec cette version de la variante {v['nom']}")


def lancer(pari: dict, variante: str, indices: list[str], protocoles: list[str], *, fils: int = 1, reprendre: int | None = None,
           changements_etrangers: str | None = None) -> dict:
    """Un tour complet. Rend le rapport écrit ; lève Refus si un contrôle ou la machine à boucles refuse."""
    v = etape2.lire_variante(variante)
    bancs, champion, juge = _controles(v, indices, protocoles)
    if reprendre is not None:
        _reprendre(reprendre, v)
    tour = reprendre if reprendre is not None else _ouvrir(pari)
    chemin = chemin_rapport(tour)
    rapport = {"tour": tour, "etape": ETAPE, "pari": pari, "variante": v, "sha256_variante": etape2.empreinte_variante(v),
               "indices": indices, "protocoles": protocoles, "protocole_juge": juge, "champion_avant": champion, "bancs": [], "verdict": None,
               "empreinte_juges": empreintes.empreinte_globale(), "sha256_code": etape2.empreinte_du_code()}
    etape2._ecrire(chemin, rapport)
    etrangers = {"changements_etrangers": changements_etrangers}
    try:
        for sym, protocole in bancs:
            res = _banc_deja_fait(sym, protocole, v) if reprendre is not None else None
            if res is None:
                try:
                    res = etape2.banc(sym, protocole, v, fils)
                except Exception:
                    _noter_grille(tour, sym, protocole, v, taille_de_grille(v), None)       # un banc en panne reste un essai
                    raise
            ligne = _noter_grille(tour, sym, protocole, v, res["n_reglages_essayes"], res)
            h = res["hors_echantillon"]
            rapport["bancs"].append({"indice": sym, "protocole": protocole, "essais": ligne["n"], "score_du_tri_pb": h["score_pb"],
                                     "gain_jour_pb": h["gain_jour_pb"], "trades": h["n_trades"], "trades_par_jour": h["trades_par_jour"],
                                     "gagnants_par_jour": h["gagnants_par_jour"], "win_rate": h["win_rate"], "n_jours": h["n_jours"]})
            etape2._ecrire(chemin, rapport)
            print(json.dumps({"tour": tour, **rapport["bancs"][-1]}, ensure_ascii=False, default=float), flush=True)
        mieux = meilleur_indice(rapport["bancs"], juge)
        off = etape2.officiel(mieux["indice"], juge, v) if mieux else None
        if off and off["score"].get("n_ordres") == 0:
            off = mieux = None
        presenter, dit = {}, None
        if off is None:
            verdict, presenter = "RIEN DE MIEUX", {"sans_candidat": "aucun indice du banc n'a donné un seul ordre à présenter au juge"}
        elif deja := _deja_jugee(off["score"].get("empreinte_table") or score.empreinte_table(score.lire_table(boucle.RACINE / off["table"])), tour):
            verdict, presenter = "RIEN DE MIEUX", {"sans_candidat": deja}
        else:
            verdict, dit = juger(tour, off, champion)
            periode = champion["periode"] if champion else off["periode"]
            presenter = {"candidat": off["table"], **({"periode": periode} if isinstance(periode[0], str) else {})}
            if verdict == "AMÉLIORÉ":
                presenter["reculs_acceptes"] = pari["reculs_acceptes"]
    except Exception as e:  # noqa: BLE001 — quelle qu'elle soit, l'erreur ferme le tour en PANNE : elle ne compte jamais comme une réussite
        rapport.update({"verdict": "PANNE", "erreur": traceback.format_exc()[-4000:]})
        etape2._ecrire(chemin, rapport)
        code, texte = _fermer(tour, "PANNE", chemin, f"Panne pendant le tour : {type(e).__name__} {str(e)[:300]}", **etrangers)
        return _clore(rapport, chemin, code, texte)
    rapport.update({"meilleur_indice": mieux, "officiel": off, "decision_du_juge": dit, "verdict": verdict,
                    "essais_inscrits": essais.compte(ETAPE, tour=tour)})
    etape2._ecrire(chemin, rapport)
    code, texte = _fermer(tour, verdict, chemin, _lecon(verdict, mieux, off, dit), **presenter, **etrangers)
    return _clore(rapport, chemin, code, texte)


def _clore(rapport: dict, chemin: Path, code: int, texte: str) -> dict:
    """Ajoute au rapport ce que la machine à boucles a inscrit ; un refus de fermeture est écrit tel quel."""
    ligne = next(t for t in boucle.lire_journal() if t["id"] == rapport["tour"])
    rapport.update({"ferme": code == 0, "fermeture": texte, "tour_inscrit": ligne})
    etape2._ecrire(chemin, rapport)
    return rapport


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pari", dest="fichier_pari", default=None, help="fichier JSON du pari, écrit avant la mesure")
    for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI):
        p.add_argument("--" + ("texte-pari" if k == "pari" else k.replace("_", "-")), dest="p_" + k, default=None)
    p.add_argument("--variante", required=True)
    p.add_argument("--indices", nargs="+", required=True, help="symboles du banc, ou « tous »")
    p.add_argument("--protocoles", nargs="+", default=["long", "court"], choices=("long", "court", "essai"))
    p.add_argument("--fils", type=int, default=1)
    p.add_argument("--reprendre", type=int, default=None, metavar="ID", help="continuer un tour coupé")
    p.add_argument("--changements-etrangers", default=None, help="à quel autre travail appartiennent les fichiers apparus pendant le tour")
    a = p.parse_args()
    try:
        pari = lire_pari(a.fichier_pari, {k: getattr(a, "p_" + k) for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI)})
        indices = etape2.symboles() if a.indices == ["tous"] else a.indices
        res = lancer(pari, a.variante, indices, a.protocoles, fils=a.fils, reprendre=a.reprendre, changements_etrangers=a.changements_etrangers)
    except (Refus, OSError, ValueError) as e:
        print("REFUS :", e)
        return 4
    print(json.dumps({"tour": res["tour"], "verdict": res["verdict"], "ferme": res["ferme"], "rapport": str(chemin_rapport(res["tour"]))}, ensure_ascii=False))
    return 4 if not res["ferme"] else 1 if res["verdict"] == "PANNE" else 0


if __name__ == "__main__":
    sys.exit(main())
