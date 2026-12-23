"""JUGE — gardien des données scellées et de la zone de contrôle (§6).

Le découpage (labo/config/decoupage.json) est fixé avant tout test :
    recherche  < contrôle < scellé  (dans l'ordre du temps)

* Une journée de séance appartient à la zone où elle COMMENCE : la frontière d'une zone est le début de la journée
  de séance qui porte la date écrite dans le découpage (17:00 à New York la veille), pas minuit UTC. Aucune journée
  n'est ainsi à cheval sur deux zones.
* Toute lecture de données passe par `verifier(debut, fin, motif, regard_controle, indice=...)` :
    - si l'intervalle touche la zone scellée alors qu'elle est verrouillée, la lecture est REFUSÉE (exception)
      et la tentative est consignée ; pendant l'ouverture, chaque lecture est consignée (quand, motif, plage) ;
    - si l'intervalle touche la zone de contrôle, la lecture est REFUSÉE sans `regard_controle=(étape, motif)` ou
      `(étape, motif, empreinte du candidat)` ; avec, le regard est inscrit au registre et compte pour un essai.
* Un REGARD sur la zone de contrôle = (étape, motif, empreinte du candidat) qui parcourt la zone UNE fois. Lire la suite
  (un autre mois, un autre indice) reste le même regard ; relire ce que ce regard a déjà lu en ouvre un nouveau.
* La zone scellée ne s'ouvre qu'une fois, à l'étape 10, porte 9 franchie avec les juges actuels, pour UN robot (l'empreinte
  annoncée est le SHA-256 de mt5/ScalpIA.ex5) et UNE période annoncée d'avance : elle part de la première journée scellée,
  compte au moins JOURS_EPREUVE_MIN journées ouvrables et ne dépasse pas aujourd'hui.
* Aucune lecture du scellé ne passe tant que l'ouverture n'est pas enregistrée dans git (dernier commit).
* Un seul verdict : `inscrire_verdict` garde au registre, d'un seul coup, la liste d'ordres jugée, son verdict, l'empreinte de toutes
  les pièces et les lignes fausses. La première inscription est définitive ; une autre liste, un autre verdict, une autre pièce ou
  d'autres lignes fausses sont refusés, et une demande sans les pièces l'est aussi. Le dossier de l'épreuve est relu : ses pièces
  doivent y être, avec leur vraie empreinte (`temoins.json`, écrit juste après, est seulement annoncé). Après usage la zone passe à l'état
  UTILISE et ne se rouvre plus.
* Un registre effacé ne remet rien à neuf : si git le connaît, l'état devient EFFACE (ou ILLISIBLE s'il est abîmé), tout est
  refusé, et le seul remède est de reprendre le fichier dans git.

Commandes :
    python outils/scelle.py etat
    python outils/scelle.py ouvrir --etape 10 --empreinte <sha256 de mt5/ScalpIA.ex5> --motif "..." \
           --periode 2026-06-01 2026-12-18
    python outils/scelle.py refermer
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import fcntl
import json
import numbers
import os
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import empreintes  # noqa: E402

DECOUPAGE = RACINE / "labo" / "config" / "decoupage.json"
REGISTRE = RACINE / "rapports" / "scelle" / "registre.json"
EX5 = RACINE / "mt5" / "ScalpIA.ex5"
JOUR = 86400
# Durée minimale de l'épreuve (mesure du 2026-12-22, rapports/etape1/corrections/scelle.md) : à 120 journées, les faux gains du pire
# scénario ne baissent plus (5,5 %, contre 10,9 % à 20 journées et 37 % à 5) et un vrai bot de Sharpe annuel 5 est reconnu
# 92 fois sur 100. La zone scellée en offrait 144 au 2026-12-18.
JOURS_EPREUVE_MIN = 120
PART_RELUE_MAX = 0.5             # au-delà, une lecture est une relecture (les juges lisent mois par mois, avec 7 jours de suite)
JOURS_DE_SUITE = 7               # jours lus après un mois pour finir ses positions (au moins ceux de outils/rejouer_ticks.py) : comptés à part
VERDICTS = ("VALIDÉ", "NON VALIDÉ")
LIGNES_DU_VERDICT = 10                                      # critères de outils/verdict_final.py, numérotés de 1 à 10
MOTIF_STABILITE = "contrôle de stabilité de la porte"          # écrit par outils/stabilite.py dans le motif de ses regards


class AccesScelleRefuse(PermissionError):
    pass


class AccesControleRefuse(PermissionError):
    """Lecture de la zone de contrôle sans regard déclaré (voir labo/donnees/acces.py)."""


class VerdictRefuse(PermissionError):
    """Seconde liste d'ordres, ou second verdict, pour l'unique épreuve."""


def _date(iso: str | None) -> _dt.date | None:
    return None if iso is None else _dt.date.fromisoformat(iso)


def _jour(d: _dt.date | None) -> int | None:
    return None if d is None else (d - _dt.date(1970, 1, 1)).days


def _debut_seance(jour: int | None) -> int | None:
    """Instant UTC du début de la journée de séance `jour` (17:00 à New York la veille)."""
    if jour is None:
        return None
    from outils.temps import debut_journee
    return int(debut_journee([jour])[0])


def _config() -> dict:
    return json.loads(DECOUPAGE.read_text(encoding="utf-8"))


def date_debut(zone: str) -> _dt.date:
    """Date (du serveur) de la première journée de séance de la zone."""
    return _date(_config()[zone]["debut"])


def jours_decoupage() -> dict:
    """Pour chaque zone : (première journée de séance, première journée qui n'en fait plus partie), en jours Unix."""
    d = _config()
    return {k: (_jour(_date(d[k]["debut"])), _jour(_date(d[k]["fin"]))) for k in ("recherche", "controle", "scelle")}


def decoupage() -> dict:
    """Pour chaque zone : (début, fin) en secondes UTC — débuts de journées de séance."""
    return {k: (_debut_seance(a), _debut_seance(b)) for k, (a, b) in jours_decoupage().items()}


def _vide() -> dict:
    return {"etat": "VERROUILLE", "ouvertures": [], "refus": [], "regards_controle": []}


def _registre_perdu(etat: str) -> dict:
    """Registre effacé ou abîmé : ce que git en connaît de plus récent (le compte des regards reste donc bon), avec un
    état qui fait tout refuser."""
    reg = _vide()
    try:
        for _, contenu in empreintes.versions_git(REGISTRE, brouille=True)[:1]:
            reg |= json.loads(contenu)
    except (empreintes.ErreurGit, ValueError, TypeError):
        pass
    return reg | {"etat": etat}


def lire_registre() -> dict:
    """Le registre. États : VERROUILLE, OUVERT, UTILISE ; EFFACE (absent alors que git le connaît) et ILLISIBLE."""
    if not REGISTRE.exists():
        return _registre_perdu("EFFACE") if empreintes.prolonge_git(REGISTRE)["connu"] else _vide()
    try:
        reg = json.loads(REGISTRE.read_text(encoding="utf-8"))
    except ValueError:
        return _registre_perdu("ILLISIBLE")
    if not isinstance(reg, dict) or not isinstance(reg.get("etat"), str) or not isinstance(reg.get("verdict", {}), dict) \
            or any(not isinstance(reg.get(k), list) or not all(isinstance(x, dict) for x in reg[k]) for k in ("ouvertures", "refus", "regards_controle")):
        return _registre_perdu("ILLISIBLE")
    return reg


def _ecrire(reg: dict) -> None:
    """Écriture d'un seul coup : une coupure ne laisse jamais un registre à moitié écrit."""
    REGISTRE.parent.mkdir(parents=True, exist_ok=True)
    tmp = REGISTRE.with_suffix(".ecriture.tmp")
    tmp.write_text(json.dumps(reg, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, REGISTRE)


@contextlib.contextmanager
def _modifier():
    """Lit le registre, laisse l'appelant le changer, l'écrit : un seul programme à la fois (aucun regard perdu quand
    plusieurs calculs lisent en même temps). Rien n'est écrit si l'appelant lève une erreur."""
    REGISTRE.parent.mkdir(parents=True, exist_ok=True)
    with open(REGISTRE.with_suffix(".verrou.tmp"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        reg = lire_registre()
        if reg["etat"] in ("EFFACE", "ILLISIBLE"):
            raise AccesScelleRefuse(f"Registre du scellé {reg['etat']} : tout est refusé. Le reprendre dans git : "
                                    f"git checkout HEAD -- {REGISTRE}")
        yield reg
        _ecrire(reg)


def _ouverture_enregistree(reg: dict) -> bool:
    """Le dernier commit contient-il cette ouverture ? Tant que non, rien ne se lit : une ouverture que git ne connaît pas
    s'oublierait en reprenant le registre d'avant."""
    try:
        tete = json.loads(empreintes.tete_git(REGISTRE) or b"{}")
    except (empreintes.ErreurGit, ValueError):
        return False
    return isinstance(tete, dict) and tete.get("etat") == "OUVERT" and tete.get("ouvertures") == reg["ouvertures"]


def scelle_lisible() -> bool:
    """La zone scellée peut-elle être lue maintenant : ouverte, et l'ouverture enregistrée dans git ?"""
    reg = lire_registre()
    return reg["etat"] == "OUVERT" and _ouverture_enregistree(reg)


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def debut_scelle() -> int:
    return decoupage()["scelle"][0]


def debut_controle() -> int:
    return decoupage()["controle"][0]


def zone_de(t: int) -> str:
    """Zone d'un instant UTC (secondes)."""
    d = decoupage()
    if t >= d["scelle"][0]:
        return "scelle"
    if t >= d["controle"][0]:
        return "controle"
    return "recherche"


def zone_de_jour(jour: int) -> str:
    """Zone d'une journée de séance (identifiant en jours Unix)."""
    d = jours_decoupage()
    if jour >= d["scelle"][0]:
        return "scelle"
    if jour >= d["controle"][0]:
        return "controle"
    return "recherche"


def _regard(regard_controle) -> tuple[int, str, str | None] | None:
    """(étape, motif, empreinte ou None) si le regard est bien formé, sinon None."""
    if not isinstance(regard_controle, (tuple, list)) or len(regard_controle) not in (2, 3):
        return None
    etape, motif = regard_controle[0], regard_controle[1]
    empreinte = regard_controle[2] if len(regard_controle) == 3 else None
    if not isinstance(etape, numbers.Integral) or isinstance(etape, bool):       # 3.9, True, « 3 » ou l'infini ne sont pas des étapes
        return None
    etape = int(etape)
    if not 1 <= etape <= 11 or not isinstance(motif, str) or not motif.strip():
        return None
    if empreinte is not None and not (isinstance(empreinte, str) and re.fullmatch(r"[0-9a-f]{16,64}", empreinte)):
        return None
    return etape, motif.strip(), empreinte


def verifier(debut_s: int, fin_s: int, motif: str = "", regard_controle: tuple | None = None, indice: str | None = None,
             couche: str = "", debut_utile_s: int | None = None) -> None:
    """Gardien de [debut_s, fin_s) (fin exclue).

    Lève AccesScelleRefuse si l'intervalle touche la zone scellée verrouillée, AccesControleRefuse s'il touche la
    zone de contrôle sans `regard_controle=(étape, motif[, empreinte du candidat])`. Un regard accepté est inscrit.
    indice : symbole lu (sans lui, la lecture est comptée comme celle d'un indice inconnu, toujours le même) ;
    couche : « ticks » pour les ticks bruts : une mesure peut lire les secondes PUIS les ticks du même mois ;
    debut_utile_s : fin de l'élan (jours lus avant la période, pour amorcer des moyennes). Les mois d'élan qui précèdent celui
    de la période utile, et les JOURS_DE_SUITE premiers jours du mois qui la suit, sont comptés à part."""
    debut_s, fin_s = int(debut_s), int(fin_s)
    ds, dc = debut_scelle(), debut_controle()
    if fin_s > ds:
        with _modifier() as reg:
            ligne = {"quand": _maintenant(), "debut": debut_s, "fin": fin_s, "motif": str(motif)}
            etat = reg["etat"]
            lisible = etat == "OUVERT" and _ouverture_enregistree(reg)
            if lisible:
                reg.setdefault("lectures_scelle", []).append(ligne | {"indice": indice, "couche": couche or "secondes"})
                reg["nb_lectures_scelle"] = reg.get("nb_lectures_scelle", 0) + 1
            else:
                reg["refus"] = (reg["refus"] + [ligne])[-200:]
                reg["nb_refus"] = reg.get("nb_refus", 0) + 1
        if etat == "OUVERT" and not lisible:
            raise AccesScelleRefuse(f"Données scellées ouvertes, mais l'ouverture n'est pas encore enregistrée dans git : enregistrer "
                                    f"d'abord le registre (git add {REGISTRE} puis git commit), puis relire.")
        if not lisible:
            raise AccesScelleRefuse(
                f"Données scellées (à partir de la journée de séance du {date_debut('scelle')}) : "
                f"accès refusé tant que l'étape 10 ne les a pas ouvertes (état : {etat}).")
    if fin_s > dc and debut_s < ds:
        regard = _regard(regard_controle)
        if regard is None:
            with _modifier() as reg:
                reg["nb_refus_controle"] = reg.get("nb_refus_controle", 0) + 1
            raise AccesControleRefuse(
                "Zone de contrôle : lecture refusée sans regard déclaré (donner regard_controle=(étape, motif) ou "
                "(étape, motif, empreinte du candidat)) ; chaque regard est compté dans la correction du nombre d'essais.")
        nom = " ".join(x for x in (str(indice or "?"), couche) if x)
        # ce qu'on lit à côté de la période utile, compté à part : les mois d'élan qui précèdent le sien, et les premiers jours du
        # mois suivant. Le début du mois de la période utile, lui, compte avec elle.
        utile = debut_s if debut_utile_s is None else min(max(int(debut_utile_s), debut_s), fin_s)
        a, b = max(debut_s, _debut_mois(utile)), fin_s
        if utile < _debut_mois(fin_s - 1) and fin_s - _debut_mois(fin_s - 1) <= JOURS_DE_SUITE * JOUR:
            b = _debut_mois(fin_s - 1)
        noter_regard_controle(*regard, plages={f"{nom} (élan et suite)": [(debut_s, a), (b, fin_s)], nom: [(a, b)]})


def _debut_mois(t: int) -> int:
    """Début (minuit UTC, en secondes) du mois civil qui contient l'instant `t`."""
    return _jour((_dt.date(1970, 1, 1) + _dt.timedelta(days=t // JOUR)).replace(day=1)) * JOUR


def _part_deja_lue(plage: tuple[int, int], lues: list) -> bool:
    """Vrai si, dans un mois civil au moins, plus de PART_RELUE_MAX de ce qu'on lit a déjà été lu par ce regard. Les deux
    premières heures de la zone (la veille au soir) comptent avec son premier mois."""
    a, b = plage
    premier = date_debut("controle")
    while a < b:
        d = max(premier, _dt.date(1970, 1, 1) + _dt.timedelta(days=a // JOUR))
        fin = min(b, _jour(_dt.date(d.year + d.month // 12, d.month % 12 + 1, 1)) * JOUR)
        relu, ici = 0, a
        for x, y in sorted((max(int(x), a), min(int(y), fin)) for x, y in lues):
            relu += max(0, y - max(x, ici))
            ici = max(ici, y)
        if relu > PART_RELUE_MAX * (fin - a):
            return True
        a = fin
    return False


def noter_regard_controle(etape: int, motif: str, empreinte: str | None = None, plages: dict | None = None, jour: str | None = None) -> int:
    """Consigne une lecture de la zone de contrôle. Renvoie le nombre total de regards (chacun compte pour un essai).

    Un regard = (étape, motif, empreinte du candidat). `plages` : {indice et couche: [(début, fin), ...]} en secondes ; sans
    elles, la lecture vaut pour toute la zone. Une lecture nouvelle prolonge le dernier regard de même clé et de même jour ; un
    autre jour, ou une relecture de ce qu'il a déjà lu, en ouvre un nouveau. Le nombre de lectures reste inscrit. `jour` : celui où
    le jugement en cours a commencé (`rejouer_ticks.un_seul_regard`) ; un jugement qui passe minuit reste un seul regard.
    Sans empreinte, on ne sait pas quel candidat regarde : un regard ne vaut alors que pour un indice et une journée."""
    regard = _regard((etape, motif, empreinte))
    if regard is None:
        raise AccesControleRefuse("Regard mal formé : (étape de 1 à 11, motif écrit, empreinte du candidat en hexadécimal ou rien).")
    dc, ds = debut_controle(), debut_scelle()
    ici = [(k, (max(int(a), dc), min(int(b), ds))) for k, liste in (plages or {"?": [(dc, ds)]}).items() for a, b in liste]
    par_indice: dict = {}                       # nom d'une plage : l'indice, puis la couche
    for k, p in ici:
        if p[1] > p[0]:
            par_indice.setdefault(k.split(" ")[0] if regard[2] is None else None, []).append((k, p))
    with _modifier() as reg:
        regards, quand = reg["regards_controle"], _maintenant()
        jour = jour or quand[:10]
        for indice, lues in (par_indice or {None: []}).items():       # rien de la zone dans ces plages : une lecture quand même
            def meme(x: dict) -> bool:
                return (x.get("etape"), x.get("motif"), x.get("empreinte")) == regard and str(x.get("quand"))[:10] == jour \
                    and (indice is None or x.get("indice") == indice)

            r = next((x for x in reversed(regards) if meme(x)), None)
            if r is None or not isinstance(r.get("plages"), dict) or any(_part_deja_lue(p, r["plages"].get(k, [])) for k, p in lues):
                r = {"quand": quand, "etape": regard[0], "motif": regard[1], "empreinte": regard[2], "lectures": 0, "plages": {}}
                r |= {} if indice is None else {"indice": indice}
                regards.append(r)
            r["lectures"] += 1
            for k, p in lues:
                r["plages"].setdefault(k, []).append(list(p))
        return len(regards)


def champion_du_motif(regard: dict) -> str | None:
    """Les 12 premiers caractères de l'empreinte du champion nommé par le motif d'un regard (None : aucun)."""
    m = re.search(r"champion ([0-9a-f]{12})", str(regard.get("motif", "")))
    return m.group(1) if m else None


def compter_regards(regards: list[dict], champion_de=champion_du_motif) -> int:
    """Nombre de regards sur la zone de contrôle que valent ces lignes du registre (D089). Au nom d'un même champion, des juges
    différents lisent les mêmes journées de la même stratégie : cela vaut autant de regards que de journées de lecture, ou que de
    listes de contrôle différentes présentées à la stabilité si elles sont plus nombreuses. Tout autre regard compte pour un.
    `champion_de(regard)` : le champion au nom duquel il compte, ou None. Même règle pour le rang d'un regard
    (outils/stabilite.py) et pour le compteur des essais (outils/boucle.py), qui n'accepte que les champions qu'il connaît."""
    autres, jours, listes = 0, {}, {}
    for r in regards:
        champion, motif = champion_de(r), str(r.get("motif", ""))
        if champion is None:
            autres += 1
            continue
        if MOTIF_STABILITE in motif and motif in listes.get(champion, ()):
            continue
        jours.setdefault(champion, set()).add(str(r.get("quand", ""))[:10])
        listes.setdefault(champion, set()).update([motif] if MOTIF_STABILITE in motif else [])
    return autres + sum(max(len(jours[c]), len(listes[c])) for c in jours)


def _porte_9() -> dict:
    """La porte de l'étape 9, réévaluée maintenant avec les juges actuels (jamais lue dans un fichier)."""
    from outils import porte                       # import tardif : la porte importe ce module
    return porte.evaluer(9)


def _periode_epreuve(periode) -> tuple[_dt.date, _dt.date]:
    """Période annoncée, contrôlée : du premier jour scellé à aujourd'hui au plus tard, assez longue pour conclure."""
    try:
        if isinstance(periode, str) or len(periode) != 2:
            raise ValueError
        d0, d1 = _date(str(periode[0])), _date(str(periode[1]))
    except (TypeError, ValueError):
        raise AccesScelleRefuse("Ouverture refusée : annoncer la période jugée (début et fin, AAAA-MM-JJ).") from None
    if d0 != date_debut("scelle") or d1 <= d0:
        raise AccesScelleRefuse(f"Ouverture refusée : la période jugée doit partir du {date_debut('scelle')} "
                                f"(première journée scellée) et finir après.")
    aujourdhui = _dt.datetime.now(_dt.timezone.utc).date()
    if d1 > aujourdhui:
        raise AccesScelleRefuse(f"Ouverture refusée : la période finit le {d1}, après aujourd'hui ({aujourdhui}) : ces journées "
                                f"n'existent pas encore.")
    n = sum((d0 + _dt.timedelta(days=k)).weekday() < 5 for k in range((d1 - d0).days))
    if n < JOURS_EPREUVE_MIN:
        raise AccesScelleRefuse(f"Ouverture refusée : {n} journées ouvrables annoncées, minimum {JOURS_EPREUVE_MIN} : "
                                f"trop court pour conclure, et la zone ne s'ouvre qu'une fois.")
    return d0, d1


def _deja_ouvert_ailleurs() -> str:
    """Une ouverture déjà enregistrée dans git, sur une autre branche ou dans un commit abandonné ("" : aucune)."""
    try:
        for commit, contenu in empreintes.versions_git(REGISTRE, partout=True):
            try:
                reg = json.loads(contenu)
            except ValueError:                      # version abîmée : `prolonge_git` la refuse déjà sur la branche courante
                continue
            if isinstance(reg, dict) and (reg.get("ouvertures") or reg.get("etat") in ("OUVERT", "UTILISE")):
                return f"git connaît déjà une ouverture (commit {commit[:8]})"
    except empreintes.ErreurGit as e:
        return str(e)
    return ""


def ouvrir(etape: int, empreinte: str, motif: str, periode=None) -> None:
    """Ouvre la zone scellée, une seule fois, pour un seul robot. `empreinte` : SHA-256 de mt5/ScalpIA.ex5, qui doit exister.
    `periode` = (début, fin) ISO, fin exclue : la période qui sera jugée, annoncée avant de voir le moindre résultat.
    La porte 9 est réévaluée et doit être franchie. Le registre doit prolonger ses versions de git, et aucune branche ne doit
    connaître d'ouverture. Rien ne se lit ensuite avant que le registre ouvert soit enregistré dans git."""
    etat = lire_registre()["etat"]
    if etat != "VERROUILLE":
        raise AccesScelleRefuse(f"Ouverture refusée : état {etat} (les données scellées ne servent qu'une fois).")
    git = empreintes.prolonge_git(REGISTRE)
    if not git["prolonge"] and (git["depot"] or RACINE in Path(os.path.abspath(REGISTRE)).parents):
        raise AccesScelleRefuse(f"Ouverture refusée : registre du scellé : {git['raison']}.")
    deja = _deja_ouvert_ailleurs()
    if deja:
        raise AccesScelleRefuse(f"Ouverture refusée : {deja} (les données scellées ne servent qu'une fois).")
    if etape != 10:
        raise AccesScelleRefuse("Ouverture refusée : seule l'étape 10 peut ouvrir les données scellées.")
    d0, d1 = _periode_epreuve(periode)
    if not EX5.is_file():
        raise AccesScelleRefuse(f"Ouverture refusée : le bot figé n'existe pas ({EX5}).")
    if empreinte != empreintes.sha256(EX5):
        raise AccesScelleRefuse(f"Ouverture refusée : l'empreinte annoncée n'est pas le SHA-256 de {EX5.name}.")
    try:
        porte9 = _porte_9()
        franchie = porte9.get("franchie") is True
        fausses = [x.get("ligne") for x in porte9.get("lignes") or [] if not x.get("ok")]
    except (Exception, SystemExit) as e:            # noqa: BLE001 — une porte qui plante n'est pas franchie
        franchie, fausses = False, [f"{type(e).__name__} : {e}"]
    if not franchie:
        raise AccesScelleRefuse(f"Ouverture refusée : la porte 9 n'est pas franchie avec les juges actuels ({fausses}).")
    with _modifier() as reg:
        if reg["etat"] != "VERROUILLE":             # un autre programme a pu ouvrir entre-temps
            raise AccesScelleRefuse(f"Ouverture refusée : état {reg['etat']} (les données scellées ne servent qu'une fois).")
        reg["etat"] = "OUVERT"
        reg["ouvertures"].append({"quand": _maintenant(), "etape": 10, "empreinte_bot": empreinte, "motif": motif,
                                  "periode": [d0.isoformat(), d1.isoformat()], "empreinte_juges": empreintes.empreinte_globale()})


def _sha256_ecrit(x) -> bool:
    return isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x) is not None


def _pieces_du_dossier(empreinte_table, pieces: dict, dossier) -> None:
    """VerdictRefuse si le dossier de l'épreuve ne contient pas ces pièces-là, ou si sa liste jugée est une autre."""
    from outils import verdict_final
    try:
        d = Path(dossier)
        nommees, table = set(verdict_final.fichiers_pieces(d)), json.loads((d / "epreuve.json").read_text(encoding="utf-8"))["table"]
        vraies = {nom: empreintes.sha256(d / nom) for nom in nommees}
    except (OSError, KeyError, TypeError, ValueError, AttributeError, RecursionError) as e:
        raise VerdictRefuse(f"Verdict refusé : le dossier de l'épreuve ne peut pas être relu ({type(e).__name__} : {e}).") from None
    if set(pieces) != nommees | {"temoins.json"} or any(pieces[k] != h for k, h in vraies.items()) or vraies[table] != empreinte_table:
        raise VerdictRefuse("Verdict refusé : les pièces données ne sont pas celles du dossier de l'épreuve.")


def _calcul_a_inscrire(empreinte_table, verdict, pieces, lignes_fausses) -> dict:
    """Le calcul que garde le registre (« jugement »), ou VerdictRefuse s'il est incomplet ou se contredit."""
    if not _sha256_ecrit(empreinte_table):
        raise VerdictRefuse("Verdict refusé : l'empreinte de la liste d'ordres (SHA-256) est absente ou mal écrite.")
    if verdict not in VERDICTS:
        raise VerdictRefuse(f"Verdict refusé : {verdict!r} (attendu : {' ou '.join(VERDICTS)}).")
    if not isinstance(pieces, dict) or not pieces or not all(isinstance(k, str) and _sha256_ecrit(h) for k, h in pieces.items()):
        raise VerdictRefuse("Verdict refusé : l'empreinte (SHA-256) de chaque pièce de l'épreuve est exigée avec lui.")
    if empreinte_table not in pieces.values():
        raise VerdictRefuse("Verdict refusé : la liste d'ordres jugée n'est pas parmi les pièces données.")
    if not isinstance(lignes_fausses, (list, tuple)) or not all(isinstance(x, int) and not isinstance(x, bool) and 1 <= x <= LIGNES_DU_VERDICT for x in lignes_fausses) \
            or len(set(lignes_fausses)) != len(lignes_fausses):
        raise VerdictRefuse(f"Verdict refusé : la liste des numéros des lignes fausses, de 1 à {LIGNES_DU_VERDICT} et chacun une fois, est exigée avec lui (vide si toutes sont vraies).")
    if (verdict == VERDICTS[0]) != (not lignes_fausses):
        raise VerdictRefuse(f"Verdict refusé : {verdict} ne va pas avec les lignes fausses {list(lignes_fausses)}.")
    return {"pieces": dict(pieces), "lignes_fausses": list(lignes_fausses)}


def inscrire_verdict(empreinte_table: str, verdict: str, pieces: dict | None = None, lignes_fausses: list | None = None, dossier=None) -> dict:
    """Inscrit au registre, dans une seule opération, la liste d'ordres jugée (son SHA-256), le verdict de l'unique épreuve
    (« verdict »), l'empreinte de toutes ses pièces et les numéros de ses lignes fausses (« jugement ») ; appelée par
    outils/verdict_final.py. Renvoie l'inscription en place.

    La première inscription est définitive et ne se fait que pendant l'ouverture. La redemander à l'identique la renvoie telle
    quelle, même après la fermeture. Une autre liste d'ordres, un autre verdict, d'autres pièces ou d'autres lignes fausses
    lèvent VerdictRefuse, et la tentative est comptée. Sans les pièces, sans les lignes fausses, ou pour une première inscription dont le
    `dossier` de l'épreuve ne contient pas ces pièces : refusé, rien d'inscrit."""
    calcul = _calcul_a_inscrire(empreinte_table, verdict, pieces, lignes_fausses)
    if lire_registre().get("verdict") is None:
        _pieces_du_dossier(empreinte_table, calcul["pieces"], dossier)
    with _modifier() as reg:
        premier = reg.get("verdict")
        if premier is None and (reg["etat"] != "OUVERT" or len(reg["ouvertures"]) != 1):
            raise VerdictRefuse(f"Verdict refusé : il s'inscrit pendant l'unique ouverture des données scellées (état : {reg['etat']}).")
        if premier is None:
            reg["jugement"] = calcul
            premier = reg["verdict"] = {"quand": _maintenant(), "empreinte_table": empreinte_table, "verdict": verdict,
                                        "empreinte_bot": reg["ouvertures"][0].get("empreinte_bot"),
                                        "empreinte_juges": empreintes.empreinte_globale()}
        meme = (premier.get("empreinte_table"), premier.get("verdict")) == (empreinte_table, verdict) and reg.get("jugement") == calcul
        if not meme:
            reg["nb_refus_verdict"] = reg.get("nb_refus_verdict", 0) + 1
    if not meme:
        raise VerdictRefuse(f"Verdict refusé : l'unique épreuve a déjà jugé la liste {str(premier.get('empreinte_table'))[:16]}… "
                            f"({premier.get('verdict')}, le {premier.get('quand')}) ; ni autre liste, ni autre verdict, ni autres pièces.")
    return dict(premier)


def refermer(pieces: dict | None = None) -> None:
    """Referme pour toujours. `pieces` : {nom de fichier: sha256} des pièces de l'épreuve, gardées au registre."""
    if lire_registre()["etat"] != "OUVERT":
        return
    with _modifier() as reg:
        if reg["etat"] == "OUVERT":
            reg["etat"] = "UTILISE"
            reg["ferme_le"] = _maintenant()
            if pieces:
                reg["pieces_epreuve"] = {str(k): str(v) for k, v in pieces.items()}


def main() -> int:
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("etat")
    o = sp.add_parser("ouvrir")
    o.add_argument("--etape", type=int, required=True)
    o.add_argument("--empreinte", required=True)
    o.add_argument("--motif", required=True)
    o.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), required=True, help="période jugée, annoncée avant l'ouverture")
    r = sp.add_parser("refermer")
    r.add_argument("--dossier", default=None, help="dossier de l'épreuve : l'empreinte de ses fichiers est gardée au registre")
    a = p.parse_args()
    if a.cmd == "etat":
        reg = lire_registre()
        print(json.dumps({"etat": reg["etat"], "ouvertures": reg["ouvertures"], "nb_refus": reg.get("nb_refus", 0),
                          "nb_refus_controle": reg.get("nb_refus_controle", 0),
                          "nb_lectures_scelle": reg.get("nb_lectures_scelle", 0), "verdict": reg.get("verdict"),
                          "registre_et_git": empreintes.prolonge_git(REGISTRE)["raison"],
                          "regards_controle": len(reg["regards_controle"]),
                          "frontieres_utc": {k: [None if x is None else _dt.datetime.fromtimestamp(x, _dt.timezone.utc).strftime("%Y-%m-%d %H:%M") for x in v]
                                             for k, v in decoupage().items()},
                          "decoupage": _config()}, indent=1, ensure_ascii=False))
        return 0
    try:
        if a.cmd == "ouvrir":
            ouvrir(a.etape, a.empreinte, a.motif, a.periode)
            print(f"Données scellées OUVERTES (usage unique). Enregistrer maintenant le registre dans git : rien ne se lit avant.\n"
                  f"    git add {REGISTRE} && git commit -m \"ouverture des données scellées\"")
        else:
            pieces = None
            if a.dossier:
                import hashlib
                pieces = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(Path(a.dossier).iterdir()) if f.is_file()}
            refermer(pieces)
            print("Données scellées refermées : état UTILISE.")
    except AccesScelleRefuse as e:
        print(str(e))
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
