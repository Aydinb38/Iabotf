"""JUGE — la porte entre deux étapes (§5). `python outils/porte.py <numéro>` affiche chaque ligne et renvoie 0
seulement si tout est vrai, ou si la « limite atteinte » du §2 est prouvée.

ÉTAPES D'OPTIMISATION (2 à 8) — six lignes, lues dans le journal des boucles et dans rapports/etape<N>/ :
  1. Alternatives     au moins MIN_TOURS tours fermés et MIN_FAMILLES familles d'idées vraiment différentes.
  2. Plateau          les PLATEAU_TOURS derniers tours (au moins PLATEAU_FAMILLES familles) n'améliorent plus le score.
  3. Défi             defi.json : un sous-agent neuf a cherché mieux ou une erreur APRÈS le dernier progrès ; chacune
                      de ses propositions a son tour de boucle fermé (ou une raison écrite : interdit par les règles) ;
                      chaque erreur signalée est corrigée ou réfutée avec sa preuve.
  4. Stabilité        stabilite.json (juge outils/stabilite.py) : périodes, zone de contrôle, réglages voisins.
  5. Reproductibilité reproductibilite.json (juge outils/reproduire.py) : la relance donne les mêmes chiffres.
  6. Juges intacts    empreintes inchangées, la porte recalcule elle-même le score du champion avec ces juges-là, et le
                      compteur automatique des essais n'a jamais diminué depuis les portes précédentes.
  + les pièces propres à l'étape (classement des indices, IA contre bot sans IA, témoin au hasard, causalité, ...).

Le champion d'une étape est celui que la machine à boucles a couronné (rapports/boucles/etat.json) : sa liste
d'ordres, son empreinte, sa période. Les rapports de stabilité, de reproductibilité, du témoin et de causalité
doivent porter l'empreinte de CETTE liste d'ordres et celle des juges actuels.

LIMITE ATTEINTE (§2) : si des lignes 1 à 4 ou des pièces restent fausses après des tentatives nombreuses et variées
(au moins LIMITE_TOURS tours fermés dans LIMITE_FAMILLES familles), rapports/etape<N>/limite_atteinte.json
{"lignes": [...], "explication": "...", "preuves": ["chemin", ...]} permet de passer : la porte l'écrit en clair et le
verdict final en tient compte. La reproductibilité et l'intégrité des juges ne se négocient jamais.

ÉTAPES 1, 9, 10, 11 : listes de preuves propres (voir les fonctions ci-dessous).

Une porte franchie est consignée dans rapports/portes/porte_<N>.json avec l'empreinte des juges.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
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
N_PIEGES_MIN = 60
ETAPES_OPTIMISATION = (2, 3, 4, 5, 6, 7, 8)
INDICES_FUSION = ["NAS100", "US500", "US30", "GER40", "UK100", "FRA40", "EUSTX50", "AUS200", "JP225", "HK50",
                  "NETH25", "CA60", "E35", "CHINAH"]
CHAMPS_INDICE = ["symbole_fusion", "devise", "taille_contrat", "point", "valeur_tick", "lot_min", "pas_lot", "lot_max",
                 "levier_par_entite", "heures", "pause", "swap_long", "swap_court", "triple_swap", "stops_level",
                 "spread_moyen_annonce", "commission", "sources", "a_verifier"]
EPREUVES_ANTIBUG = ["compilation_vierge", "predictions_ia_mt5_python", "trades_ex5_et_moteur", "test_complet_sans_erreur",
                    "coupure_et_redemarrage", "marche_ferme_spread_gap_refus", "capital_lot_marge", "graphique_double_suffixe_mode",
                    "fonctionnement_prolonge"]
REUSSI, PROPRIETAIRE = "REUSSI", "A_FAIRE_PAR_LE_PROPRIETAIRE"


# ------------------------------------------------------------------ outils
def _json(chemin: Path):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _sha(chemin: Path) -> str | None:
    try:
        return hashlib.sha256(chemin.read_bytes()).hexdigest()
    except OSError:
        return None


def _ligne(nom: str, ok: bool, detail: str, negociable: bool = True, mention: str | None = None) -> dict:
    return {"ligne": nom, "ok": bool(ok), "detail": detail, "negociable": bool(negociable), "mention": mention}


def _empreintes(racine: Path) -> dict:
    """État des empreintes des juges de `racine`, lues dans SON registre (docs/EMPREINTES.json)."""
    return empreintes.verifier(racine, racine / "docs" / "EMPREINTES.json")


def _essais_jamais_diminues(racine: Path) -> tuple[bool, str]:
    """Le compteur automatique des essais ne peut que monter : on le compare au compte noté à chaque porte franchie
    (un journal des essais effacé ou raccourci rendrait la correction du nombre d'essais trop douce)."""
    actuel = int(boucle.compte_essais()["n_essais"])
    notes = [((_json(f) or {}).get("essais") or {}).get("n_essais") for f in sorted((racine / "rapports" / "portes").glob("porte_*.json"))]
    plus_haut = max([int(x) for x in notes if isinstance(x, (int, float))], default=0)
    return actuel >= plus_haut, f"{actuel} essais comptés (plus haut compte noté à une porte : {plus_haut})"


def _existe(rel: str, racine: Path) -> bool:
    return bool(rel) and isinstance(rel, str) and (racine / rel).exists()


def _norme(x: str) -> str:
    return boucle._norme(x)


# ------------------------------------------------------------------ étapes 2 à 8
def _tours(etape: int) -> list[dict]:
    return [t for t in boucle.lire_journal() if t["etape"] == etape]


def champion_de(n: int, racine: Path = RACINE) -> dict:
    """Le champion couronné par la machine à boucles, relu et recalculé par la porte.

    Renvoie {"present", "sha256" (None si la liste d'ordres a changé ou manque), "score_recalcule", "verdict",
    "score_enregistre", "meme_score", "table", "periode"}."""
    c = (boucle.lire_etat().get("champions") or {}).get(str(n))
    if not c or not c.get("table"):
        return {"present": False, "sha256": None, "detail": "aucun champion couronné par la machine à boucles"}
    chemin = racine / c["table"]
    sha = _sha(chemin)
    if sha is None or sha != c.get("sha256"):
        return {"present": True, "sha256": None, "table": c.get("table"),
                "detail": "la liste d'ordres du champion est absente ou a changé depuis son couronnement"}
    from outils import score
    try:
        sc = score.calculer(score.lire_table(chemin), boucle._vers_periode(c["periode"]))
    except Exception as e:  # noqa: BLE001 — une pièce illisible rend la ligne fausse
        return {"present": True, "sha256": sha, "table": c.get("table"), "verdict": "ILLISIBLE", "meme_score": False,
                "detail": f"score du champion non recalculable : {type(e).__name__} : {e}"}
    enregistre = c.get("score")
    meme = sc.get("score") is not None and enregistre is not None and abs(sc["score"] - enregistre) <= 1e-9 * max(1.0, abs(enregistre))
    return {"present": True, "sha256": sha, "table": c.get("table"), "periode": c.get("periode"), "verdict": sc.get("verdict"),
            "score_recalcule": sc.get("score"), "score_enregistre": enregistre, "meme_score": bool(meme),
            "detail": f"score recalculé {sc.get('score')} (enregistré {enregistre}), verdict {sc.get('verdict')}"}


def _pieces_etape(n: int, d: Path, racine: Path, sha_champion: str | None, globale: str) -> list[dict]:
    """Pièces exigées en plus des six lignes."""
    L = []

    def du_juge(j, juge: str) -> bool:
        """Rapport produit par le bon juge, avec les juges actuels, sur la liste d'ordres du champion."""
        return bool(j) and j.get("juge") == juge and j.get("empreinte_juges") == globale \
            and sha_champion is not None and j.get("sha256_champion") == sha_champion

    if n == 2:
        j = _json(d / "classement.json") or {}
        cl = j.get("classement") or []
        noms = {x.get("indice") for x in cl}
        absents = j.get("indices_sans_donnees") or {}
        couverts = all((i in noms) or (i in absents and len(str(absents[i])) >= 20) for i in INDICES_FUSION)
        ok = bool(cl) and couverts and j.get("premier") in noms and j.get("challenger") in noms and j.get("premier") != j.get("challenger")
        L.append(_ligne("Pièce : classement de tous les indices", ok,
                        f"{len(cl)} indices classés, {len(absents)} sans données (raison écrite) ; premier {j.get('premier')}, challenger {j.get('challenger')}"))
    if n == 3:
        L.append(_ligne("Pièce : recherche des sources (synthèse lue)", _existe("docs/recherche/SYNTHESE.md", racine),
                        "docs/recherche/SYNTHESE.md"))
        j = _json(d / "reserve.json") or {}
        L.append(_ligne("Pièce : réserve d'occasions mesurée", bool(j.get("familles")) and j.get("occasions_par_jour") is not None,
                        f"{len(j.get('familles') or [])} familles de signaux, {j.get('occasions_par_jour')} occasions par jour"))
    if n >= 4:
        j = _json(d / "temoin.json")
        L.append(_ligne("Pièce : le champion bat les deux témoins au hasard", du_juge(j, "outils/temoin.py") and j.get("bat_le_hasard") is True,
                        f"valeur p = {(j or {}).get('p_valeur')} ; rapport du juge sur le champion actuel : {du_juge(j, 'outils/temoin.py')}"))
        j = _json(d / "causalite.json")
        L.append(_ligne("Pièce : le champion ne lit pas le futur", du_juge(j, "outils/causalite.py") and j.get("causal") is True,
                        f"{(j or {}).get('n_coupes')} coupes, {len((j or {}).get('ecarts') or [])} écart(s) ; rapport du juge sur le champion "
                        f"actuel : {du_juge(j, 'outils/causalite.py')}"))
        j = _json(d / "rejeu_ticks.json")
        L.append(_ligne("Pièce : le champion tient quand ses ordres sont rejoués au tick",
                        du_juge(j, "outils/rejouer_ticks.py") and j.get("tient_au_tick") is True
                        and j.get("memes_ordres_que_le_champion") is True,
                        f"score au tick {(j or {}).get('score_au_tick')} pb/j contre {(j or {}).get('score_rapide')} avec le moteur rapide ; "
                        f"raisons : {(j or {}).get('raisons') or 'aucune'} ; rapport du juge sur le champion actuel : "
                        f"{du_juge(j, 'outils/rejouer_ticks.py')}"))
    if n == 4:
        j = _json(d / "ia_contre_sans_ia.json") or {}
        cmp_ = j.get("comparaison") or {}
        ok = j.get("juge") == "outils/comparer.py" and j.get("decision") == "candidat" and cmp_.get("au_dela_du_bruit") is True \
            and j.get("empreinte_juges") == globale and sha_champion is not None \
            and (j.get("entrees") or {}).get("sha256_candidat") == sha_champion
        L.append(_ligne("Pièce : l'IA bat nettement le même bot sans IA", ok,
                        f"décision {j.get('decision')} ; écart {cmp_.get('ecart_croissance_pb')} pb/j ; au-delà du bruit : {cmp_.get('au_dela_du_bruit')}"))
        L.append(_ligne("Pièce : probabilités de l'IA vérifiées (calibration)", _existe(f"rapports/etape{n}/calibration.json", racine), "calibration.json"))
        L.append(_ligne("Pièce : étude des trades et des journées perdants", _existe(f"rapports/etape{n}/erreurs.md", racine), "erreurs.md"))
    if n == 5:
        L.append(_ligne("Pièce : surface objectif × stop × durée", _existe(f"rapports/etape{n}/surface.json", racine), "surface.json"))
    if n == 6:
        L.append(_ligne("Pièce : entonnoir des occasions et coût de chaque filtre", _existe(f"rapports/etape{n}/entonnoir.json", racine), "entonnoir.json"))
    if n == 7:
        j = _json(d / "risque.json") or {}
        L.append(_ligne("Pièce : courbe risque, gain, perte maximale, probabilité de ruine", bool(j.get("courbe")) and j.get("choix") is not None,
                        f"{len(j.get('courbe') or [])} niveaux de risque simulés"))
    if n == 8:
        L.append(_ligne("Pièce : journal des tours globaux", _existe("docs/TOURS.md", racine), "docs/TOURS.md"))
        j = _json(d / "challenger.json") or {}
        L.append(_ligne("Pièce : le challenger de l'étape 2 a repassé l'épreuve",
                        j.get("juge") == "outils/comparer.py" and j.get("decision") in ("candidat", "champion") and j.get("empreinte_juges") == globale,
                        f"décision : {j.get('decision')}"))
        L.append(_ligne("Pièce : fréquence de réentraînement mesurée", _existe(f"rapports/etape{n}/reentrainement.json", racine), "reentrainement.json"))
    return L


def criteres_optimisation(n: int, racine: Path = RACINE) -> list[dict]:
    d = racine / "rapports" / f"etape{n}"
    tours = _tours(n)
    clos = [t for t in tours if t.get("verdict") and t["verdict"] != "PANNE"]
    ouverts = [t["id"] for t in tours if not t.get("verdict")]
    familles = sorted({_norme(t["famille"]) for t in clos})
    L = []
    # 1. alternatives
    L.append(_ligne("1. Alternatives", len(clos) >= MIN_TOURS and len(familles) >= MIN_FAMILLES,
                    f"{len(clos)} tours fermés, {len(familles)} familles ({', '.join(familles) or 'aucune'}) ; exigé : {MIN_TOURS} tours, {MIN_FAMILLES} familles"))
    # 2. plateau
    derniers = clos[-PLATEAU_TOURS:]
    fam_d = {_norme(t["famille"]) for t in derniers}
    plateau = len(derniers) == PLATEAU_TOURS and all(t["verdict"] != "AMÉLIORÉ" for t in derniers) \
        and len(fam_d) >= PLATEAU_FAMILLES and not ouverts
    L.append(_ligne("2. Plateau", plateau,
                    f"derniers tours : {[t['verdict'] for t in derniers]} dans {len(fam_d)} familles ; tours encore ouverts : {ouverts}"))
    # 3. défi
    defi = _json(d / "defi.json")
    progres = [t for t in clos if t["verdict"] == "AMÉLIORÉ"]
    dernier_progres = max((t.get("fin", "") for t in progres), default="")
    ok_defi, detail = False, "defi.json absent"
    if defi:
        par_id = {t["id"]: t for t in tours}
        props = defi.get("propositions") or []
        errs = defi.get("erreurs") or []
        manques = []
        for pr in props:
            t = par_id.get(pr.get("tour"))
            teste = bool(t) and bool(t.get("verdict")) and t["verdict"] != "PANNE" and t.get("debut", "") >= defi.get("quand", "~")
            ecartee = isinstance(pr.get("ecartee"), str) and len(pr["ecartee"].strip()) >= 20
            if not (teste or ecartee):
                manques.append(str(pr.get("id")))
        for er in errs:
            if er.get("statut") not in ("corrigee", "infondee") or not str(er.get("preuve") or "").strip():
                manques.append("erreur:" + str(er.get("id")))
        ok_defi = bool(defi.get("quand")) and defi["quand"] >= dernier_progres and _existe(defi.get("rapport", ""), racine) \
            and (len(props) + len(errs)) >= 1 and not manques
        detail = (f"défi du {defi.get('quand')} (dernier progrès : {dernier_progres or 'aucun'}) ; {len(props)} propositions, "
                  f"{len(errs)} erreurs signalées ; non traitées : {manques or 'aucune'}")
    L.append(_ligne("3. Défi", ok_defi, detail))
    # champion couronné par la machine à boucles, recalculé ici
    ch = champion_de(n, racine)
    sha_c = ch.get("sha256")
    globale = empreintes.empreinte_globale(racine)
    # 4. stabilité
    st = _json(d / "stabilite.json") or {}
    L.append(_ligne("4. Stabilité", st.get("juge") == "outils/stabilite.py" and st.get("stable") is True and sha_c is not None
                    and st.get("sha256_champion") == sha_c and st.get("empreinte_juges") == globale,
                    f"périodes {(st.get('periodes') or {}).get('ok')}, contrôle {(st.get('controle') or {}).get('ok')}, "
                    f"voisins {(st.get('voisins') or {}).get('ok')} ; sur le champion actuel : {sha_c is not None and st.get('sha256_champion') == sha_c}"))
    # 5. reproductibilité
    rp = _json(d / "reproductibilite.json") or {}
    fichiers = rp.get("fichiers") or []
    intacts = bool(fichiers) and all(_sha(racine / str(x.get("enregistre"))) == x.get("sha256") for x in fichiers)
    ok_rp = rp.get("juge") == "outils/reproduire.py" and rp.get("identique") is True and sha_c is not None \
        and rp.get("sha256_champion") == sha_c and intacts and rp.get("empreinte_juges") == globale
    L.append(_ligne("5. Reproductibilité", ok_rp, f"relance identique : {rp.get('identique')} ({rp.get('n_ecarts', '?')} écart(s)) ; "
                    f"{len(fichiers)} fichier(s) relancé(s), inchangés depuis : {intacts}", negociable=False))
    # 6. juges intacts
    v = _empreintes(racine)
    essais_ok, essais_detail = _essais_jamais_diminues(racine)
    ok_j = v["intacts"] and ch.get("present") and sha_c is not None and ch.get("verdict") == "OK" and ch.get("meme_score") is True \
        and essais_ok
    L.append(_ligne("6. Juges intacts", ok_j,
                    f"empreintes intactes : {v['intacts']} {v['ecarts'] or ''} ; champion : {ch.get('detail')} ; regels notés : {v.get('regels', 0)} ; "
                    f"{essais_detail}", negociable=False))
    return L + _pieces_etape(n, d, racine, sha_c, globale)


def limite_atteinte(n: int, lignes: list[dict], racine: Path = RACINE) -> dict | None:
    """Renvoie la limite acceptée, ou None."""
    j = _json(racine / "rapports" / f"etape{n}" / "limite_atteinte.json")
    if not j:
        return None
    fausses = [x for x in lignes if not x["ok"]]
    if any(not x["negociable"] for x in fausses):
        return None
    clos = [t for t in _tours(n) if t.get("verdict") and t["verdict"] != "PANNE"]
    familles = {_norme(t["famille"]) for t in clos}
    declarees = {str(x) for x in (j.get("lignes") or [])}
    preuves = j.get("preuves") or []
    ok = len(clos) >= LIMITE_TOURS and len(familles) >= LIMITE_FAMILLES \
        and all(x["ligne"] in declarees for x in fausses) and len(str(j.get("explication") or "")) >= 80 \
        and len(preuves) >= 1 and all(_existe(p, racine) for p in preuves)
    if not ok:
        return None
    return {"lignes": [x["ligne"] for x in fausses], "explication": j["explication"], "preuves": preuves,
            "tours": len(clos), "familles": len(familles)}


# ------------------------------------------------------------------ étape 1 : le laboratoire
def _calibrage(chemin: Path, racine: Path) -> tuple[bool, str]:
    """Un rapport de calibrage est bon si l'ensemble et chaque indice sont dans la tolérance, avec le moteur actuel."""
    c = _json(chemin) or {}
    syms = {k: v for k, v in c.items() if not k.startswith("_") and isinstance(v, dict)}
    bons = sum(1 for v in syms.values() if v.get("ok") is True)
    actuel = c.get("_empreinte_moteur") == empreintes.empreinte_groupe("moteur", racine)
    ok = len(syms) >= 10 and bons == len(syms) and (c.get("_ensemble") or {}).get("ok") is True and actuel
    return ok, f"{bons}/{len(syms)} indices dans la tolérance, ensemble {(c.get('_ensemble') or {}).get('ok')}, moteur actuel : {actuel}"


def criteres_etape1(racine: Path = RACINE) -> list[dict]:
    from outils import scelle, stats
    d = racine / "rapports" / "etape1"
    L = []
    # fiche des indices
    j = _json(racine / "labo" / "config" / "indices_fusion.json") or {}
    fiches = j.get("indices", j)
    if isinstance(fiches, list):
        fiches = {str(x.get("symbole_fusion")): x for x in fiches if isinstance(x, dict)}
    manque = [i for i in INDICES_FUSION if i not in fiches or any(c not in fiches[i] for c in CHAMPS_INDICE)]
    L.append(_ligne("Fiche des 14 indices (point, tick, contrat, lots, marge, distances, séances, pause, swaps, limites)",
                    bool(fiches) and not manque, f"indices incomplets ou absents : {manque or 'aucun'}"))
    # historique et qualité
    q = _json(d / "qualite_donnees.json") or {}
    syms = q.get("symboles") or {}
    L.append(_ligne("Historique de ticks le plus long possible, trous / doublons / heures contrôlés",
                    q.get("verdict") == "OK" and len(syms) >= 10,
                    f"{len(syms)} indices contrôlés ; verdict {q.get('verdict')} ; sans données : {sorted((q.get('indices_sans_donnees') or {}).keys())}"))
    # moteur rapide contre le moteur exact au tick : ordres admis, puis toutes les décisions (silences traversés)
    ok1, d1 = _calibrage(d / "calibrage_moteur.json", racine)
    ok2, d2 = _calibrage(d / "calibrage_moteur_trous.json", racine)
    L.append(_ligne("Moteur rapide vérifié ordre par ordre contre le moteur exact au tick", ok1 and ok2,
                    f"ordres admis : {d1} ; avec les silences de la source : {d2}"))
    # moteur contre le testeur MT5
    m = _json(d / "verif_mt5.json") or {}
    statut = m.get("statut")
    rejeu = m.get("rejeu_mql5") or {}
    rejeu_ok = rejeu.get("ok") is True and rejeu.get("empreinte_moteur_ticks") == empreintes.empreinte_groupe("moteur_ticks", racine)
    ok_mt5 = statut == "IDENTIQUE" or (statut == "NON_VERIFIE_DANS_MT5" and len(str(m.get("raison") or "")) >= 40
                                        and len(m.get("tentatives") or []) >= 3 and rejeu_ok)
    L.append(_ligne("Moteur comparé trade par trade au testeur MT5", ok_mt5,
                    f"statut : {statut} ; rejeu des règles du moteur en MQL5 dans le testeur MT5 : {rejeu.get('identiques')}/{rejeu.get('ordres')} "
                    f"ordres identiques, moteur au tick actuel : {rejeu_ok}",
                    mention=("NON VÉRIFIÉ DANS MT5 : " + str(m.get("raison"))) if statut == "NON_VERIFIE_DANS_MT5" else None))
    # pièges
    p = _json(d / "pieges.json") or {}
    pieges = p.get("pieges") or []
    rates = [x.get("nom") for x in pieges if not x.get("attrape")]
    L.append(_ligne("Pièges : témoin au hasard, lecture du futur, interdits, scellé, boucles, portes",
                    len(pieges) >= N_PIEGES_MIN and not rates and p.get("empreinte_juges") == empreintes.empreinte_globale(racine),
                    f"{len(pieges) - len(rates)}/{len(pieges)} pièges attrapés (minimum {N_PIEGES_MIN}) ; ratés : {rates or 'aucun'} ; "
                    f"faits avec les juges actuels : {p.get('empreinte_juges') == empreintes.empreinte_globale(racine)}", negociable=False))
    # méthodes statistiques : niveau de prudence mesuré, puis relecture
    np_ = _json(d / "niveau_prudent.json") or {}
    L.append(_ligne("Niveau de prudence de la borne basse choisi par la mesure",
                    np_.get("conforme") is True and np_.get("niveau_du_juge") == stats.NIVEAU_PRUDENT,
                    f"niveau du juge {stats.NIVEAU_PRUDENT} ; niveau retenu par la mesure {np_.get('niveau_retenu')} ; conforme : {np_.get('conforme')}"))
    r = _json(d / "relecture_juges.json") or {}
    rem = r.get("remarques") or []
    ouvertes = [x.get("id") for x in rem if x.get("statut") not in ("corrigee", "ecartee")]
    sans_preuve = [x.get("id") for x in rem if not str(x.get("preuve") or "").strip()]
    L.append(_ligne("Méthodes statistiques et juges relus par des sous-agents",
                    bool(r.get("rapports")) and all(_existe(x, racine) for x in r.get("rapports", [])) and bool(rem)
                    and not ouvertes and not sans_preuve,
                    f"{len(r.get('rapports') or [])} rapports de relecture, {len(rem)} remarques, non traitées : {ouvertes or 'aucune'}, "
                    f"sans preuve écrite : {sans_preuve or 'aucune'}"))
    # découpage et scellé
    reg = scelle.lire_registre()
    d0 = scelle.date_debut("scelle")
    fuite = []
    base = racine / "donnees" / "s1"
    if base.exists():
        for f in base.glob("*/*.npz"):
            try:
                if (int(f.name[:4]), int(f.name[5:7])) >= (d0.year, d0.month):
                    fuite.append(f.name)
            except ValueError:
                pass
    L.append(_ligne("Découpage figé avant tout test, données scellées verrouillées",
                    reg.get("etat") == "VERROUILLE" and not reg.get("ouvertures") and not fuite,
                    f"état {reg.get('etat')} ; ouvertures {len(reg.get('ouvertures') or [])} ; fichiers scellés hors de leur dossier : {len(fuite)}",
                    negociable=False))
    # empreintes
    v = _empreintes(racine)
    L.append(_ligne("Empreintes SHA-256 des juges enregistrées et intactes", v["intacts"],
                    f"gelées : {v['geles']} ; écarts : {v['ecarts'] or 'aucun'}", negociable=False))
    return L


# ------------------------------------------------------------------ étape 9 : le fichier qui compile
def criteres_etape9(racine: Path = RACINE) -> list[dict]:
    d = racine / "rapports" / "etape9"
    L = []
    mq5, ex5 = racine / "mt5" / "ScalpIA.mq5", racine / "mt5" / "ScalpIA.ex5"
    c = _json(d / "compilation.json") or {}
    ok_c = mq5.exists() and ex5.exists() and c.get("erreurs") == 0 and c.get("avertissements") == 0 \
        and c.get("sha256_mq5") == _sha(mq5) and c.get("sha256_ex5") == _sha(ex5) and _existe(c.get("journal", ""), racine)
    L.append(_ligne("Un seul fichier ScalpIA.mq5, compilé sans erreur ni avertissement, ScalpIA.ex5 fourni", ok_c,
                    f"erreurs {c.get('erreurs')}, avertissements {c.get('avertissements')}, source et .ex5 conformes au journal : "
                    f"{c.get('sha256_mq5') == _sha(mq5) and c.get('sha256_ex5') == _sha(ex5)}", negociable=False))
    e = _json(d / "epreuves.json") or {}
    ep = {x.get("nom"): x for x in (e.get("epreuves") or [])}
    for nom in EPREUVES_ANTIBUG:
        x = ep.get(nom) or {}
        res = x.get("resultat")
        ok = (res == REUSSI and _existe(x.get("preuve", ""), racine)) or \
             (res == PROPRIETAIRE and len(str(x.get("raison") or "")) >= 40)
        L.append(_ligne(f"Épreuve anti-bug : {nom}", ok and e.get("sha256_ex5") == _sha(ex5),
                        f"{res} ; preuve : {x.get('preuve') or x.get('raison')}",
                        mention="à faire par le propriétaire : " + str(x.get("raison")) if res == PROPRIETAIRE else None))
    r = _json(d / "relecture_code.json") or {}
    rem = r.get("remarques") or []
    ouvertes = [x.get("id") for x in rem if x.get("statut") not in ("corrigee", "ecartee")]
    L.append(_ligne("Relecture ligne par ligne par un sous-agent qui n'a pas écrit le code",
                    _existe(r.get("rapport", ""), racine) and not ouvertes and r.get("sha256_mq5_relu") is not None,
                    f"{len(rem)} remarques, non traitées : {ouvertes or 'aucune'}"))
    v = _empreintes(racine)
    L.append(_ligne("Juges intacts", v["intacts"], f"écarts : {v['ecarts'] or 'aucun'}", negociable=False))
    return L


# ------------------------------------------------------------------ étape 10 : l'épreuve finale
def criteres_etape10(racine: Path = RACINE) -> list[dict]:
    from outils import scelle, verdict_final
    d = racine / "rapports" / "etape10"
    dossier = d / "epreuve"
    L = []
    vj = _json(d / "verdict.json") or {}
    reg = scelle.lire_registre()
    L.append(_ligne("Épreuve finale exécutée sur les données scellées", (dossier / "epreuve.json").exists() and bool(vj.get("lignes")),
                    "dossier de l'épreuve " + ("présent" if (dossier / "epreuve.json").exists() else "absent")
                    + ", verdict " + ("présent" if vj else "absent"), negociable=False))
    ouv = reg.get("ouvertures") or []
    ex5 = racine / "mt5" / "ScalpIA.ex5"
    L.append(_ligne("Données scellées utilisées une seule fois, avec le bot figé",
                    reg.get("etat") == "UTILISE" and len(ouv) == 1 and ouv[0].get("empreinte_bot") == _sha(ex5),
                    f"état {reg.get('etat')}, {len(ouv)} ouverture(s), bot figé = .ex5 livré : {bool(ouv) and ouv[0].get('empreinte_bot') == _sha(ex5)}",
                    negociable=False))
    relu = verdict_final.relire(dossier, vj) if (dossier / "epreuve.json").exists() and vj else {"ok": False, "ecarts": ["pièces absentes"]}
    gardees = reg.get("pieces_epreuve") or {}
    pieces_intactes = bool(gardees) and all(_sha(dossier / nom) == h for nom, h in gardees.items() if nom != "temoins.json" or (dossier / nom).exists())
    L.append(_ligne("Le verdict vient du calcul", relu.get("ok") is True and vj.get("juge") == "outils/verdict_final.py"
                    and vj.get("verdict") in (verdict_final.VALIDE, verdict_final.NON_VALIDE) and pieces_intactes,
                    f"verdict enregistré : {vj.get('verdict')} ; recalculé par la porte : {relu.get('verdict')} ; écarts : {relu.get('ecarts') or 'aucun'} ; "
                    f"pièces inchangées depuis la fermeture du scellé : {pieces_intactes}", negociable=False))
    v = _empreintes(racine)
    essais_ok, essais_detail = _essais_jamais_diminues(racine)
    L.append(_ligne("Juges intacts", v["intacts"] and vj.get("empreinte_juges") == empreintes.empreinte_globale(racine) and essais_ok,
                    f"écarts : {v['ecarts'] or 'aucun'} ; verdict rendu avec les juges actuels : "
                    f"{vj.get('empreinte_juges') == empreintes.empreinte_globale(racine)} ; {essais_detail}", negociable=False))
    return L


# ------------------------------------------------------------------ évaluation
def evaluer(n: int, racine: Path = RACINE) -> dict:
    if n == 1:
        lignes = criteres_etape1(racine)
    elif n in ETAPES_OPTIMISATION:
        lignes = criteres_optimisation(n, racine)
    elif n == 9:
        lignes = criteres_etape9(racine)
    elif n == 10:
        lignes = criteres_etape10(racine)
    elif n == 11:
        from outils import verifier_livraison
        r = verifier_livraison.verifier(racine)
        lignes = [_ligne(x["ligne"], x["ok"], x["detail"], negociable=False, mention=x.get("mention")) for x in r["lignes"]]
    else:
        raise SystemExit("étape inconnue (1 à 11)")
    tout = all(x["ok"] for x in lignes)
    limite = None if tout or n not in ETAPES_OPTIMISATION else limite_atteinte(n, lignes, racine)
    return {"etape": n, "lignes": lignes, "franchie": bool(tout or limite is not None), "tout_vrai": tout,
            "limite_atteinte": limite, "mentions": [x["mention"] for x in lignes if x.get("mention")]}


def _commit(racine: Path) -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=racine, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etape", type=int)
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
    if res["franchie"]:
        res.update({"quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "empreinte_juges": empreintes.empreinte_globale(), "commit": _commit(RACINE), "juge": "outils/porte.py",
                    "essais": boucle.compte_essais()})
        d = RACINE / "rapports" / "portes"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"porte_{a.etape}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0 if res["franchie"] else 1


if __name__ == "__main__":
    sys.exit(main())
