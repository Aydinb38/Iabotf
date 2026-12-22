"""Un tour de la machine à boucles pour l'étape 2, en une commande : une variante du banc, un pari, un verdict du juge.

    python3 -m labo.banc.tour_etape2 --pari pari.json --variante ia_direction --indices tous --protocoles long court
    python3 -m labo.banc.tour_etape2 --reprendre 7 --variante ia_direction        (tour coupé, ou mis en pause)
    python3 -m labo.banc.tour_etape2 --aider 7 --variante ia_direction            (second programme, en même temps que le premier)

Le PARI est écrit avant la mesure, dans un fichier JSON (ou par les options du même nom, qui l'emportent) :
    {"idee": "B-03", "famille": "ia direction", "approche": "arbres boostés, avantage de direction",
     "pari": "score positif sur au moins un indice", "abandon": "aucun indice au-dessus de zéro",
     "changement": null, "mesures_en_recul": ["trades_par_jour"], "reculs_acceptes": "l'idée est de ne garder que les trades les plus sûrs"}
`changement` : ce qui a changé d'important si l'approche a déjà échoué. `mesures_en_recul` (noms exacts de boucle.MESURES_SUIVIES,
trois au plus) et `reculs_acceptes` (la raison) vont ensemble, ou pas du tout. Un recul s'annonce ici ou jamais : une liste qui
gagne au score mais recule sur une mesure non annoncée ferme le tour « RIEN DE MIEUX », et elle ne revient plus dans l'étape.
« Avant la mesure » se vérifie au compteur des essais : si un banc de ces mêmes réglages y est déjà (commande directe, tour en pause ou
coupé puis fermé en PANNE), même sous un autre nom de variante, le tour ne s'ouvre qu'avec les reculs annoncés par le tour d'alors.

Déroulement (aucun journal n'est écrit ici : tout passe par outils/boucle.py, outils/essais.py et outils/comparer.py) :
  1. contrôles avant l'ouverture : variante lisible, variante et code du banc identiques au dernier commit, mois du jeu présents,
     protocole du champion parmi ceux demandés, aucun recul annoncé après avoir vu le résultat ;
  2. `boucle ouvrir` (sans branche : une variante est un fichier de réglages) ; la variante, les indices, les protocoles et le
     nombre de fils sont inscrits au journal avec le pari ;
  3. banc de la variante sur chaque indice et chaque protocole ; `etape2.banc` inscrit TOUS les réglages de la grille au
     compteur avant de mesurer, ratés, pannes et coupures compris ;
  4. liste d'ordres officielle du meilleur indice sur le protocole jugé : celui du champion en place, sinon « long » s'il est
     demandé. Le meilleur : plus haut score du tri parmi les indices qui ont des trades, puis trades gagnants par jour ;
  5. comparaison avec le champion par le juge, sur les journées du champion ;
  6. `boucle fermer`, avec la demande qui découle du juge et de rien d'autre :
        aucun champion et liste acceptée ........ POINT DE DÉPART
        le juge donne le candidat gagnant ....... AMÉLIORÉ
        le juge garde le champion ............... RIEN DE MIEUX (aucun ordre à présenter, ou liste déjà jugée : pareil)
        liste refusée, comparaison impossible ... BLOQUÉ
        une erreur pendant le tour .............. PANNE
        ouverture retouchée au journal .......... PANNE (la machine refuse tout autre verdict)
  7. rapport rapports/etape2/tours/<id>.json. `verdict_demande` est ce que ce programme a demandé ; `verdict` est celui que la
     machine a inscrit au journal, relu après la fermeture : un « AMÉLIORÉ » demandé peut se fermer « RIEN DE MIEUX ».

COUPURES. Un tour coupé (machine arrêtée, tâche tuée) reste ouvert : --reprendre ID le continue, avec le pari, les indices, les
protocoles et les fils inscrits à l'ouverture ; toute différence est refusée, un code du banc ou des juges changés aussi. Un banc
fini pendant ce tour est relu si ses empreintes sont intactes (variante, code, juges, données, rapport, décisions, recette, modèles) ; les
autres sont refaits. Rien n'est compté deux fois : le compteur reconnaît chaque grille à son empreinte. --pause-apres SECONDES arrête
proprement après le banc en cours : c'est le moyen de rendre le verrou de la machine régulièrement.

DEUX PROGRAMMES. --aider ID prend les bancs du tour ouvert ID en partant du dernier, pendant que le premier programme part du
premier. Aucun banc n'est fait deux fois (`etape2.seul_sur_le_banc`), l'aide n'écrit que les fichiers de ses bancs et le compteur ;
le premier programme relit tout dans l'ordre et ferme seul le tour. Le rapport est le même qu'avec un seul programme.
    flock -w 3000 VERROU_1 python3 -m labo.banc.tour_etape2 --pari ... &      puis, quand « TOUR 7 OUVERT » est écrit :
    flock -w 3000 VERROU_2 python3 -m labo.banc.tour_etape2 --aider 7 --variante ia_direction

Le protocole « essai » est refusé hors d'un bac à sable (--bac-a-sable DOSSIER) : ses chiffres ne servent à aucune décision.
Code retour : 0 si le tour est fermé par un verdict du juge, 1 en cas de panne, 4 si un juge refuse (tour non ouvert ou laissé
ouvert), 5 si le tour est en pause (--reprendre le continue).
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import io
import json
import sys
import time
import traceback
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo.banc import etape2  # noqa: E402
from outils import boucle, comparer, empreintes, essais, score  # noqa: E402

ETAPE = etape2.ETAPE
CHAMPS_DU_PARI = ("idee", "famille", "approche", "pari", "abandon")
FACULTATIFS_DU_PARI = ("changement", "mesures_en_recul", "reculs_acceptes")
VRAI_JOURNAL = RACINE / "rapports" / "boucles" / "journal.jsonl"
CODE_DU_BANC = (*sorted(Path(__file__).parent.glob("*.py")), Path(__file__).with_name("change_indicatif.json"), RACINE / "labo" / "mesures" / "capital.py")


class Refus(Exception):
    """Un juge ou un contrôle refuse : rien n'est inventé à la place."""


def lire_pari(fichier: str | None, options: dict, reprise: bool = False) -> dict:
    """Pari complet, du fichier puis des options ; Refus s'il manque un champ (il s'écrit AVANT la mesure). À la reprise d'un tour,
    il peut manquer : c'est celui de l'ouverture qui vaut."""
    p = json.loads(Path(fichier).read_text(encoding="utf-8")) if fichier else {}
    if not isinstance(p, dict) or set(p) - {*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI}:
        raise Refus(f"pari mal formé : champs attendus {[*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI]}")
    p |= {k: x for k, x in options.items() if x is not None}
    vides = [k for k in CHAMPS_DU_PARI if not isinstance(p.get(k), str) or not p[k].strip()]
    if vides and not reprise:
        raise Refus(f"pari incomplet, à écrire avant la mesure : {vides}")
    if bool(p.get("mesures_en_recul")) != bool(p.get("reculs_acceptes")):
        raise Refus("mesures_en_recul (noms exacts) et reculs_acceptes (la raison) vont ensemble, ou pas du tout")
    return {k: p.get(k) for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI)}


def _boucle(commande, **args) -> tuple[int, str]:
    """Appelle une commande de la machine à boucles ; rend (code, ce qu'elle a dit)."""
    dit = io.StringIO()
    with contextlib.redirect_stdout(dit):
        code = commande(argparse.Namespace(**args))
    print(dit.getvalue(), end="", flush=True)
    return code, dit.getvalue().strip()


def _fermer(tour: int, verdict: str, rapport: Path, lecon: str, **plus) -> tuple[int, str]:
    args = {"candidat": None, "periode": None, "periodes": None, "sans_candidat": None, "regard_controle": None,
            "changements_etrangers": None, "idees_nees": None, "juge": None, "premier": verdict == boucle.DEPART} | plus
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
    (res.get("comparaison") or {}).pop("comparaison_deja_vue", None)            # vrai seulement après une coupure : le rapport reste celui d'un seul tenant
    if off["score"]["verdict"] != "OK" or res["decision"] == "indeterminee":
        return "BLOQUÉ", res
    return ("AMÉLIORÉ" if res["decision"] == "candidat" else "RIEN DE MIEUX"), res


def _lecon(mieux: dict | None, off: dict | None, dit: dict | None) -> str:
    """Ce que la mesure a montré. Le verdict n'y est pas : la machine l'inscrit elle-même, et il peut différer de la demande."""
    if mieux is None:
        return "Aucun indice n'a donné un seul ordre : aucun réglage de la grille n'a une borne prudente positive avant les journées de test."
    s = off["score"]
    chiffres = f"score {s['score']:.3f} pb/j, {s['trades_par_jour']:.2f} trades/j, win rate {100 * s['win_rate']:.1f} %, équilibre {100 * s['win_rate_equilibre']:.1f} %" \
        if s.get("score") is not None else f"liste {s['verdict']} : {'; '.join(s.get('raisons') or [])[:200]}"
    raison, reculs = (dit or {}).get("raison"), [x["mesure"] for x in (dit or {}).get("reculs") or []]
    return f"Meilleur indice {off['fusion']} ({off['protocole']}) : {chiffres}." + (f" Juge : {raison}." if raison else "") \
        + (f" Mesures qui reculent : {', '.join(reculs)}." if reculs else "")


def exiger_enregistre(v: dict) -> None:
    """Refuse un tour dont la variante ou le code du banc n'est pas, tel quel, dans le dernier commit (rien à vérifier dans un bac à
    sable sans dépôt git)."""
    if not boucle._depot():
        if boucle.JOURNAL.resolve() == VRAI_JOURNAL.resolve():
            raise Refus("pas de dépôt git : impossible de prouver que la variante et le code du banc sont enregistrés")
        return
    absents = [f.name for f in (etape2.VARIANTES / f"{v['nom']}.json", *CODE_DU_BANC) if empreintes.tete_git(f) != f.read_bytes()]
    if absents:
        raise Refus(f"à enregistrer dans git avant le tour (absents du dernier commit, ou changés depuis) : {', '.join(absents)}")


def _controles(v: dict, indices: list[str], protocoles: list[str]) -> tuple[list[tuple[str, str]], dict | None, str]:
    """Tout ce qui se vérifie avant d'ouvrir un tour : (bancs à faire, champion en place, protocole jugé)."""
    inconnus = [s for s in indices if s not in etape2.symboles()]
    if inconnus or not indices:
        raise Refus(f"indices inconnus : {inconnus} (connus : {etape2.symboles()})")
    if "essai" in protocoles and boucle.JOURNAL.resolve() == VRAI_JOURNAL.resolve():
        raise Refus("le protocole « essai » ne sert qu'à la mise au point : ses chiffres n'entrent pas dans les vrais journaux")
    exiger_enregistre(v)
    champion = boucle.champion_de_depart(boucle.lire_etat(), ETAPE)[0]
    juge = protocole_du_champion(champion, protocoles, indices)
    bancs = [(s, p) for s in indices for p in _protocoles(s, protocoles)]
    trous = {f"{s} {p}": m for s, p in bancs if (m := etape2.mois_manquants(s, p))}
    if trous:
        raise Refus("mois du jeu de données pas encore construits : " + " ; ".join(f"{k} ({len(m)} mois, ex. {m[0]})" for k, m in trous.items()))
    essais.lire()
    return bancs, champion, juge


def _refuser_une_annonce_tardive(v: dict, bancs: list[tuple[str, str]], mesures: list[str]) -> None:
    """Un recul s'annonce avant d'avoir vu le résultat (D080). Dès qu'un banc de ces réglages est au compteur, seule vaut l'annonce du
    tour pendant lequel il y est entré la première fois : la même règle que la machine à boucles, qui ne connaît que les listes."""
    lignes = essais.lire()
    tours, ouvertures = {t["id"]: t for t in boucle.lire_journal()}, boucle._ouvertures(lignes)
    for sym, protocole in bancs:
        vue = etape2.premiere_vue(sym, protocole, v, lignes)
        if vue is None:
            continue
        t = tours.get(lignes[vue].get("tour"))
        place, empreinte = ouvertures.get((t or {}).get("id"), (vue, None))
        permis = ((t.get("reculs_annonces") or {}).get("mesures") or []) if place < vue and empreinte == boucle._empreinte_ouverture(t) else []
        if tard := [str(m) for m in mesures if m not in permis]:
            ou = f"pendant le tour {t['id']}, qui ne l'annonçait pas" if t else "hors de tout tour"
            raise Refus(f"recul annoncé trop tard ({', '.join(tard)}) : ces réglages ont déjà été mesurés sur {sym} {protocole} {ou} "
                        f"({lignes[vue]['quand']}) ; ouvrir le tour sans cette annonce, ou essayer une autre variante")


def _annonce(v: dict, indices: list[str], protocoles: list[str], fils: int) -> str:
    """Ce que le tour va mesurer, inscrit au journal des boucles dès l'ouverture (champ « sans_branche ») : la reprise s'y tient."""
    return (f"tour de banc : une variante est un fichier de réglages déjà enregistré, aucun code ne change pendant le tour ; variante {v['nom']} "
            f"({etape2.empreinte_variante(v)}) ; indices : {' '.join(indices)} ; protocoles : {' '.join(protocoles)} ; fils : {fils}")


def _ouvrir(pari: dict, annonce: str) -> int:
    code, dit = _boucle(boucle.cmd_ouvrir, etape=ETAPE, sans_branche=annonce, **{k: pari[k] for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI)})
    if code:
        raise Refus(f"tour non ouvert : {dit}")
    return boucle.lire_journal()[-1]["id"]


def chemin_rapport(tour: int) -> Path:
    return etape2.DOSSIER / "tours" / f"{tour}.json"


def _tour(tour: int) -> dict | None:
    """Le tour tel qu'il est au journal des boucles à cet instant."""
    return next((t for t in boucle.lire_journal() if t["id"] == tour), None)


def _retouchee(tour: int) -> bool:
    """Ce qui a été écrit à l'ouverture a-t-il changé au journal depuis ? (la même épreuve que la machine à la fermeture)"""
    ouverture = boucle._ouvertures(essais.lire()).get(tour)
    return bool(ouverture) and ouverture[1] != boucle._empreinte_ouverture(_tour(tour))


@contextlib.contextmanager
def _seul_sur_le_tour(tour: int):
    """Un tour n'est mené que par un seul programme à la fois (l'aide, elle, ne prend que des bancs)."""
    chemin = chemin_rapport(tour).with_suffix(".verrou")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Refus(f"le tour {tour} est déjà mené par un autre programme (pour l'aider : --aider {tour})") from None
        try:
            yield
        finally:
            chemin.unlink(missing_ok=True)


def _annonce_au_journal(t: dict) -> dict:
    """Le pari tel que la machine l'a inscrit à l'ouverture."""
    reculs = t.get("reculs_annonces") or {}
    return {k: t["abandon_si" if k == "abandon" else k] for k in (*CHAMPS_DU_PARI, "changement")} \
        | {"mesures_en_recul": reculs.get("mesures"), "reculs_acceptes": reculs.get("raison")}


def _comme_au_journal(pari: dict) -> dict:
    """Le pari du rapport, écrit comme la machine l'écrit (mesures rangées, raison sans blancs autour)."""
    return pari | {"mesures_en_recul": sorted(set(pari["mesures_en_recul"])) if pari.get("mesures_en_recul") else None,
                   "reculs_acceptes": pari["reculs_acceptes"].strip() if pari.get("reculs_acceptes") else None}


def _reprendre(tour: int, v: dict, pari: dict | None, indices: list[str] | None, protocoles: list[str] | None, fils: int | None) -> dict:
    """Rapport d'un tour coupé encore ouvert, à continuer tel qu'il a été annoncé. Ce qui est redonné à la reprise doit être
    identique, et le rapport doit dire la même chose que le journal des boucles, écrit à l'ouverture. Un tour dont l'ouverture a été
    retouchée au journal est rendu tel quel : il ne peut plus que se fermer en PANNE."""
    t = _tour(tour)
    if t is None or t.get("verdict") or t["etape"] != ETAPE:
        raise Refus(f"le tour {tour} n'est pas un tour ouvert de l'étape {ETAPE}")
    avant = etape2._lire(chemin_rapport(tour))
    if not avant:
        raise Refus(f"le tour {tour} n'a pas de rapport : il a été coupé avant toute mesure, le fermer en PANNE (outils/boucle.py fermer)")
    if _retouchee(tour):
        return avant
    if avant.get("sha256_variante") != etape2.empreinte_variante(v):
        raise Refus(f"le tour {tour} n'a pas été ouvert avec cette version de la variante {v['nom']}")
    ecrit = avant["pari"]
    if t["sans_branche"] != _annonce(v, avant["indices"], avant["protocoles"], avant["fils"]) or _comme_au_journal(ecrit) != _annonce_au_journal(t):
        raise Refus(f"le rapport du tour {tour} ne dit pas la même chose que le journal des boucles : le remettre comme il était à l'ouverture")
    autres = [k for k, x in (pari or {}).items() if x is not None and x != ecrit[k]]
    autres += [nom for nom, x in (("indices", indices), ("protocoles", protocoles)) if x is not None and list(x) != avant[nom]]
    autres += ["fils"] if fils is not None and fils != avant["fils"] else []
    if autres:
        raise Refus(f"le tour {tour} se reprend tel qu'il a été ouvert ; changé depuis : {', '.join(autres)}")
    if (avant["sha256_code"], avant["empreinte_juges"]) != (etape2.empreinte_du_code(), empreintes.empreinte_globale()):
        raise Refus(f"le code du banc ou un juge a changé depuis l'ouverture du tour {tour} : le remettre comme il était, ou fermer le tour en PANNE "
                    f"(outils/boucle.py fermer) et en ouvrir un autre")
    if ((boucle.lire_etat()["champions"].get(str(ETAPE)) or {}).get("tour")) == tour:
        raise Refus(f"le tour {tour} a été coupé au milieu de sa fermeture : son champion est déjà dans {boucle.ETAT.name} alors que le tour est encore "
                    f"ouvert au journal ; remettre {boucle.ETAT.name} comme il était avant (git), puis reprendre")
    return avant


def lancer(pari: dict | None, variante: str, indices: list[str] | None, protocoles: list[str] | None, *, fils: int | None = None,
           reprendre: int | None = None, changements_etrangers: str | None = None, pause_apres: float | None = None) -> dict:
    """Un tour complet. Rend le rapport écrit ; lève Refus si un contrôle ou la machine à boucles refuse. À la reprise, le pari,
    les indices, les protocoles et les fils sont ceux de l'ouverture : ils peuvent manquer (None), pas différer."""
    v = etape2.lire_variante(variante)
    if reprendre is None:
        fils = 1 if fils is None else int(fils)
        pari = {k: pari.get(k) for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI)}
        controles = _controles(v, indices, protocoles)
        if isinstance(pari["mesures_en_recul"], (list, tuple)):            # mal écrite, l'annonce est refusée par la machine à boucles
            _refuser_une_annonce_tardive(v, controles[0], pari["mesures_en_recul"])
        tour = _ouvrir(pari, _annonce(v, indices, protocoles, fils))
        with _seul_sur_le_tour(tour):
            return _derouler(tour, v, pari, indices, protocoles, fils, controles, None, changements_etrangers, pause_apres)
    with _seul_sur_le_tour(reprendre):
        avant = etape2._lire(chemin_rapport(reprendre))
        if avant and not avant.get("ferme") and (_tour(reprendre) or {}).get("verdict"):       # coupé juste après la fermeture : rien à refaire
            return _clore(avant, chemin_rapport(reprendre), 0, "tour déjà fermé au journal ; rapport complété après une coupure")
        avant = _reprendre(reprendre, v, pari, indices, protocoles, fils)
        controles = _controles(v, avant["indices"], avant["protocoles"])
        return _derouler(reprendre, v, avant["pari"], avant["indices"], avant["protocoles"], avant["fils"], controles, avant, changements_etrangers, pause_apres)


def aider(tour: int, variante: str, pause_apres: float | None = None) -> list[str]:
    """Second programme : fait les bancs du tour ouvert `tour` que personne n'a faits ni commencés, en partant du dernier. Il n'écrit
    ni le rapport du tour, ni le journal des boucles. Rend les bancs qu'il a faits."""
    v, t0, faits = etape2.lire_variante(variante), time.time(), []
    avant = _reprendre(tour, v, None, None, None, None)
    if _retouchee(tour):
        raise Refus(f"l'ouverture du tour {tour} a été retouchée au journal : il ne peut plus que se fermer en PANNE")
    for sym, protocole in reversed(_controles(v, avant["indices"], avant["protocoles"])[0]):
        if pause_apres is not None and faits and time.time() - t0 >= pause_apres:
            break
        with etape2.seul_sur_le_banc(v["nom"], sym, protocole, attendre=False) as libre:
            if libre and etape2.banc_fini(sym, protocole, v, avant["fils"], tour) is None:
                etape2.banc(sym, protocole, v, avant["fils"], tour=tour)
                faits.append(f"{sym} {protocole}")
                print(json.dumps({"tour": tour, "aide": faits[-1]}, ensure_ascii=False), flush=True)
    return faits


def _derouler(tour: int, v: dict, pari: dict, indices: list[str], protocoles: list[str], fils: int, controles: tuple, avant: dict | None,
              changements_etrangers: str | None, pause_apres: float | None) -> dict:
    """Les bancs, la liste officielle, le juge et la fermeture d'un tour ouvert (`avant` : son rapport, s'il est repris)."""
    (bancs, champion, juge), chemin, t0 = controles, chemin_rapport(tour), time.time()
    rapport = {"tour": tour, "etape": ETAPE, "pari": pari, "variante": v, "sha256_variante": etape2.empreinte_variante(v), "indices": indices,
               "protocoles": protocoles, "fils": fils, "protocole_juge": juge, "champion_avant": champion, "bancs": [], "verdict_demande": None,
               "verdict": None, "ferme": False, "empreinte_juges": empreintes.empreinte_globale(), "sha256_code": etape2.empreinte_du_code(),
               "avant_reprise": [*avant.pop("avant_reprise"), avant] if avant else []}
    etrangers = {"changements_etrangers": changements_etrangers}
    if avant and _retouchee(tour):                                             # rien à mesurer : ce tour n'annonce plus rien de sûr
        return _panne(rapport, chemin, OUVERTURE_RETOUCHEE, **etrangers)
    etape2._ecrire(chemin, rapport)
    calcules = 0
    try:
        for i, (sym, protocole) in enumerate(bancs):
            if pause_apres is not None and calcules and time.time() - t0 >= pause_apres:
                rapport["fermeture"] = f"en pause : {i} bancs finis sur {len(bancs)} ; continuer avec --reprendre {tour}"
                etape2._ecrire(chemin, rapport)
                return rapport
            with etape2.seul_sur_le_banc(v["nom"], sym, protocole):
                # la grille est inscrite au compteur avant la mesure ; un banc fini pendant ce tour est relu, jamais refait ni recompté
                res = etape2.banc_fini(sym, protocole, v, fils, tour)
                if res is None:
                    res, calcules = etape2.banc(sym, protocole, v, fils, tour=tour), calcules + 1
            h = res["hors_echantillon"]
            rapport["bancs"].append({"indice": sym, "protocole": protocole, "essais": res["n_reglages_essayes"], "score_du_tri_pb": h["score_pb"],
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
            demande, presenter = "RIEN DE MIEUX", {"sans_candidat": "aucun indice du banc n'a donné un seul ordre à présenter au juge"}
        elif deja := _deja_jugee(off["score"].get("empreinte_table") or score.empreinte_table(score.lire_table(boucle.RACINE / off["table"])), tour):
            demande, presenter = "RIEN DE MIEUX", {"sans_candidat": deja}
        else:
            demande, dit = juger(tour, off, champion)
            periode = champion["periode"] if champion else off["periode"]
            presenter = {"candidat": off["table"], **({"periode": periode} if isinstance(periode[0], str) else {})}
        rapport.update({"meilleur_indice": mieux, "officiel": off, "decision_du_juge": dit, "verdict_demande": demande,
                        "essais_inscrits": essais.compte(ETAPE, tour=tour)})
        etape2._ecrire(chemin, rapport)
        if _retouchee(tour):
            return _panne(rapport, chemin, OUVERTURE_RETOUCHEE, **etrangers)
    except Exception as e:  # noqa: BLE001 — quelle qu'elle soit, l'erreur ferme le tour en PANNE : elle ne compte jamais comme une réussite
        rapport["erreur"] = traceback.format_exc()[-4000:]
        return _panne(rapport, chemin, f"Panne pendant le tour : {type(e).__name__} {str(e)[:300]}", **etrangers)
    code, texte = _fermer(tour, demande, chemin, _lecon(mieux, off, dit), **presenter, **etrangers)
    return _clore(rapport, chemin, code, texte)


OUVERTURE_RETOUCHEE = "Ouverture retouchée : ce que le tour annonçait (idée, pari, reculs) a changé au journal depuis, son résultat ne prouve plus rien."


def _panne(rapport: dict, chemin: Path, lecon: str, **etrangers) -> dict:
    rapport["verdict_demande"] = "PANNE"
    etape2._ecrire(chemin, rapport)
    return _clore(rapport, chemin, *_fermer(rapport["tour"], "PANNE", chemin, lecon, **etrangers))


def _clore(rapport: dict, chemin: Path, code: int, texte: str) -> dict:
    """Ajoute au rapport ce que la machine à boucles a inscrit : le verdict est celui du journal, None si la fermeture est refusée."""
    ligne = _tour(rapport["tour"])
    rapport.update({"verdict": ligne.get("verdict"), "ferme": code == 0, "fermeture": texte, "raison_de_la_fermeture": ligne.get("raison_de_la_fermeture"),
                    "tour_inscrit": ligne})
    etape2._ecrire(chemin, rapport)
    return rapport


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pari", dest="fichier_pari", default=None, help="fichier JSON du pari, écrit avant la mesure")
    for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI):
        p.add_argument("--" + ("texte-pari" if k == "pari" else k.replace("_", "-")), dest="p_" + k, default=None, nargs="+" if k == "mesures_en_recul" else None)
    p.add_argument("--variante", required=True)
    p.add_argument("--indices", nargs="+", default=None, help="symboles du banc, ou « tous » (obligatoire à l'ouverture)")
    p.add_argument("--protocoles", nargs="+", default=None, help="à l'ouverture : long et court par défaut", choices=("long", "court", "essai"))
    p.add_argument("--fils", type=int, default=None, help="fils d'exécution de l'apprentissage (1 par défaut ; à la reprise, ceux de l'ouverture)")
    p.add_argument("--reprendre", type=int, default=None, metavar="ID", help="continuer un tour coupé ou en pause, tel qu'il a été ouvert")
    p.add_argument("--aider", type=int, default=None, metavar="ID", help="faire des bancs du tour ouvert ID à côté du programme qui le mène")
    p.add_argument("--pause-apres", type=float, default=None, metavar="SECONDES", help="ne plus commencer de banc après cette durée (un au moins est fait) ; le tour reste ouvert")
    p.add_argument("--changements-etrangers", default=None, help="à quel autre travail appartiennent les fichiers apparus pendant le tour")
    p.add_argument("--bac-a-sable", default=None, metavar="DOSSIER", help="répétition : rapports et journaux dans ce dossier")
    a = p.parse_args()
    if a.bac_a_sable:
        from labo.banc import pieces
        pieces.installer(Path(a.bac_a_sable))
    options = {k: getattr(a, "p_" + k) for k in (*CHAMPS_DU_PARI, *FACULTATIFS_DU_PARI)}
    try:
        if a.aider is not None:
            if a.reprendre is not None or a.fichier_pari or a.indices or a.protocoles or a.fils or any(options.values()):
                raise Refus("--aider ne prend que la variante : le reste est celui du tour ouvert")
            faits = aider(a.aider, a.variante, a.pause_apres)
            print(json.dumps({"tour": a.aider, "bancs_faits_par_l_aide": faits}, ensure_ascii=False))
            return 0
        pari = lire_pari(a.fichier_pari, options, reprise=a.reprendre is not None)
        if a.reprendre is None and not a.indices:
            raise Refus("--indices est obligatoire à l'ouverture d'un tour")
        protocoles = a.protocoles or (["long", "court"] if a.reprendre is None else None)
        indices = etape2.symboles() if a.indices == ["tous"] else a.indices
        res = lancer(pari, a.variante, indices, protocoles, fils=a.fils, reprendre=a.reprendre, changements_etrangers=a.changements_etrangers,
                     pause_apres=a.pause_apres)
    except (Refus, OSError, ValueError, empreintes.ErreurGit) as e:
        print("REFUS :", e)
        return 4
    return _dire(res)


def _dire(res: dict) -> int:
    """La ligne affichée à la fin (le verdict du journal, jamais celui qui était demandé) et le code retour."""
    ligne = {"tour": res["tour"], "verdict": res["verdict"], "verdict_demande": res["verdict_demande"], "ferme": res["ferme"],
             "raison": res.get("raison_de_la_fermeture"), "rapport": str(chemin_rapport(res["tour"]))}
    print(json.dumps({k: x for k, x in ligne.items() if x is not None}, ensure_ascii=False))
    if not res["ferme"]:
        return 5 if res["verdict_demande"] is None else 4
    return 1 if res["verdict"] == "PANNE" else 0


if __name__ == "__main__":
    sys.exit(main())
