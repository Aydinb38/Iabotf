"""JUGE — la machine à boucles (§5) : elle compte les tours, le temps, les progrès et les échecs à ma place.

Un tour de boucle = une idée, un seul changement, un pari écrit AVANT le test, un verdict clair APRÈS :
    AMÉLIORÉ · RIEN DE MIEUX · BLOQUÉ · PANNE        (une panne ou un test incomplet n'est jamais une réussite)
    POINT DE DÉPART                                  (premier champion d'une étape : un tour et un essai, jamais un progrès)

Règles appliquées par le script (pas par moi) :

Idées
  * deux échecs, ou trois pannes, de la même approche dans l'étape -> elle est INTERDITE, sauf si l'on écrit en au moins
    20 caractères (trois mots différents au moins) ce qui a changé d'important (--changement), avec une phrase nouvelle ;
  * plus de progrès (les 3 derniers tours de l'étape sont de la même famille, sans amélioration)
    -> une AUTRE FAMILLE d'idées est imposée ;
  * un nom déguisé ne trompe pas ces deux règles : les noms sont comparés sans casse, accents, chiffres, ponctuation,
    pluriels, petits mots, ordre des mots ni faute de frappe (`cle_nom`). Les symboles d'indice (US30, US500...) et les
    unités de temps (M1, M15, H1...) sont gardés : ils changent l'idée. Un même indice sous deux noms (DE30, GER40) reste
    le même. Famille quasi identique à une autre de l'étape : refusée, reprendre le nom exact ; si ce sont vraiment deux
    mots différents à une lettre près, l'écrire (--changement). Approche quasi identique : refusée sans --changement, et dans
    tous les cas ses échecs s'ajoutent à ceux de l'autre. Un synonyme passe : seul un humain peut le voir ;
  * une liste d'ordres déjà jugée dans un autre tour (même empreinte) n'est pas un nouvel essai : refusée, sauf si le juge
    l'avait donnée gagnante et qu'elle n'a jamais été couronnée (tour fermé par erreur, ou en panne) ;
  * un tour ne s'ouvre pas quand un autre est encore ouvert à une autre étape.

Verdicts
  * « AMÉLIORÉ » n'est jamais cru sur parole : le script relance LUI-MÊME le juge outils/comparer.py sur la liste
    d'ordres du candidat (--candidat) et sur celle du champion en place, dont il garde l'empreinte ; les scores
    inscrits au journal sont les scores OFFICIELS rendus par ce juge (une victoire au départage ne les change pas) ;
  * étape 2, --premier : la première liste d'ordres acceptée par le juge du score devient un POINT DE DÉPART ;
  * étapes 3 à 8 : on part du champion de l'étape précédente. --premier avec sa liste (ou sans --candidat) la reprend
    comme POINT DE DÉPART ; toute autre liste doit la battre par le juge de la comparaison ;
  * le candidat est jugé sur les journées du champion, ni plus ni moins. Zone scellée : refusée. Zone de contrôle :
    un regard déclaré est exigé (--regard-controle MOTIF) ;
  * la première liste d'une étape se juge sur une des deux fenêtres de labo/config/periodes_jugees.json, en entier (D108) ; un indice
    à historique court n'a que la courte. Les listes suivantes se jugent sur les mêmes journées qu'elle ;
  * le levier du compte dépend de l'indice (D065) : `ouvrir --indice` (nom du courtier ou symbole du laboratoire) le fixe avant le
    test. Les listes du tour sont notées avec lui, le champion garde l'indice de son couronnement. Sans indice : levier 20, et
    le tour, le jugement et le champion disent `indice: null`. Contre un champion qui a un indice, un tour sans indice ne juge
    aucune liste, même pour une reprise : un petit indice y serait noté au levier 20 ;
  * « garde si le score monte au-delà du bruit et que rien d'autre ne recule ; sinon, annule entièrement » (§5). Un recul
    n'est permis que s'il est annoncé à l'OUVERTURE du tour, avec le pari (ouvrir --mesures-en-recul : le nom exact des mesures,
    trois au plus ; --reculs-acceptes : pourquoi c'est le prix de l'idée). Si une mesure non annoncée recule, le tour se ferme
    « RIEN DE MIEUX », quel que soit le verdict demandé, et la liste n'est plus présentable : après le jugement, aucune phrase
    ne l'accepte. Une liste déjà notée ou comparée avant l'ouverture, à n'importe quelle étape, même par un juge lancé seul, garde
    l'annonce du tour d'alors ; la même stratégie écrite un peu autrement (même Sharpe, mêmes journées) aussi ;
  * l'empreinte de ce qui est écrit à l'ouverture est gardée au compteur des essais : un tour retouché après coup au journal ne
    se ferme plus qu'en PANNE. Limites : celui qui retoucherait les deux journaux à la main (git le montre), et une liste dont
    on a changé quelques ordres pour qu'elle ne ressemble plus à celle qui a été vue ;
  * une comparaison que le juge ne peut pas trancher n'est jamais une victoire ;
  * chaque décision du juge reste au journal (`jugements`, `decision_du_juge`), même si la fermeture est refusée. Un tour
    fermé autrement que « AMÉLIORÉ » alors que le juge a donné une liste gagnante contre le champion porte
    `progres_refuse_par_le_chercheur: true`, même si cette liste n'a été vue que par outils/comparer.py, hors de la boucle.
    La marque est levée quand la liste est couronnée ensuite dans la même étape. Une liste présentée avec une PANNE n'est
    pas jugée (`candidat_non_juge`) : elle peut l'être plus tard.

Essais (outils/essais.py)
  * tous comptés, ratés compris : un tour fermé compte au moins un essai, PANNE comprise ; un candidat refusé avant la
    comparaison est inscrit avant le refus. `essais` = nombre d'essais inscrits pendant ce tour ;
  * chaque tour garde le nombre d'essais lus dans tout le journal (`nb_essais_lus`). S'il a baissé depuis, le journal a été effacé ou
    raccourci : rien ne s'ouvre, ne se compare ni ne se ferme tant qu'il n'est pas remis depuis git. Pareil si une ligne inscrite
    depuis, même pendant le tour, a été effacée ou réécrite (témoin du journal, outils/essais.py) ;
  * aux étapes 2 à 8, fermer un échec sans liste d'ordres demande une raison d'au moins 20 caractères (--sans-candidat).
  * un regard sur la zone de contrôle compte pour un essai. Les juges lancés au nom d'une même liste jugée par la boucle à cette
    étape (témoin, causalité, rejeu au tick, stabilité) comptent ensemble un regard par journée de lecture, à partir du moment
    où la boucle l'a jugée (`_regards_distincts`) : ceux d'avant comptent un par un, pour toujours.

Traces
  * chaque tour vit sur sa branche git (exp/eN-tNNN) : gardé -> fusionné ; sinon -> annulé entièrement
    (seuls les rapports et le journal reviennent sur la branche principale) ;
  * avec --sans-branche, un échec ou une panne ne se ferme pas tant que des fichiers suivis par git ont changé pendant
    le tour (hors rapports/ et docs/IDEES.md). Changement déjà enregistré par un commit : même refus (hors docs/), sauf
    s'il appartient à un autre travail et que c'est écrit (--changements-etrangers). Fichier neuf que git ne suit pas : pareil ;
  * un tour avec branche ne s'ouvre pas sur un travail non enregistré (hors rapports/ et docs/IDEES.md) : un échec l'emporterait ;
  * les fichiers ignorés par git et modifiés pendant le tour (hors donnees/) sont listés dans le tour : git ne peut pas
    les remettre en état. Limite : un fichier ignoré qui a été effacé ne se voit pas ;
  * une liste d'ordres couronnée est copiée dans rapports/boucles/champions/<sha256 du fichier> et son tour porte ses
    empreintes et celles du champion battu, avec la période sur laquelle ce champion avait été jugé (`champion_battu.periode`) :
    la porte peut refaire la comparaison et voir si les journées étaient les mêmes. Ces copies sont suivies par git, et la
    machine s'en sert quand la liste d'origine manque ou a changé.

Étapes sans liste d'ordres (1, 9, 10, 11 : outils, code de l'EA, épreuve, livraison) : « AMÉLIORÉ » exige le rapport
qu'un juge figé écrit pendant la fermeture : la machine lance elle-même le juge nommé (--juge, avec ses arguments ; liste et
étapes : JUGES_LANCES), et ne croit que son code de retour et le rapport qu'il vient d'écrire là où ELLE le demande (--sortie)
ou à sa place fixe connue. Un fichier présenté n'est jamais cru. Une fois les juges gelés, un seul écart avec le gel (le juge,
un module qu'il importe, un fichier de code inconnu) fait tout refuser. Le même juge avec les mêmes arguments ne sert pas deux
fois si rien n'a changé dans le projet. Ce que le juge a dit est gardé dans rapports/boucles/juges/tNNN.json, son rapport
dans tNNN_rapport.json, et dans le tour (`juge_lance`).

Plusieurs programmes à la fois : l'ouverture et la fin de la fermeture se font sous un verrou, les fichiers sont remplacés en
entier. Une fermeture ratée ne défait que ce qu'elle a écrit. Si le champion change pendant un jugement, la fermeture est refusée.

Commandes :
  python outils/boucle.py ouvrir --etape 3 --idee ORB-1 --famille ouverture --approche "cassure ouverture, sortie fixe" \
         --pari "score +2 pb/j" --abandon "si le gain brut ne couvre pas le spread" [--sans-branche "raison"] \
         [--changement "ce qui a changé d'important"] \
         [--mesures-en-recul trades_par_jour --reculs-acceptes "l'idée est de ne garder que les trades les plus sûrs"]
  python outils/boucle.py fermer --id 12 --verdict "RIEN DE MIEUX" --rapport rapports/etape3/t012.json --lecon "..." \
         [--candidat rapports/etape3/tables/t012.parquet --periode 2021-01-01 2025-12-01 | --sans-candidat "raison"] \
         [--premier] [--regard-controle "motif"]
  python outils/boucle.py fermer --id 30 --verdict "AMÉLIORÉ" --lecon "..." --juge "outils/qualite_donnees.py"
  python outils/boucle.py etat [--etape 3]
  python outils/boucle.py compte
"""
from __future__ import annotations

import argparse
import calendar
import contextlib
import datetime as _dt
import fcntl
import functools
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
DOSSIER = RACINE / "rapports" / "boucles"
JOURNAL = DOSSIER / "journal.jsonl"
ETAT = DOSSIER / "etat.json"
PERIODES_JUGEES = "labo/config/periodes_jugees.json"     # les seules fenêtres jugées aux étapes 2 à 8 (D052, D108)
DEPART = "POINT DE DÉPART"
VERDICTS = ("AMÉLIORÉ", "RIEN DE MIEUX", "BLOQUÉ", "PANNE", DEPART)
ECHECS = ("RIEN DE MIEUX", "BLOQUÉ")
RECUL = "recul non annoncé"                          # la liste gagne au score, mais une autre mesure recule sans annonce : annulée
MAX_ECHECS_IDENTIQUES = 2
MAX_PANNES_IDENTIQUES = 3
RAISON_MIN = 20                                      # une raison écrite : au moins ce nombre de caractères
MOTS_MIN = 3                                         # et au moins ce nombre de mots différents
TOURS_SANS_PROGRES = 3
ETAPES_SANS_SCORE = (1, 9, 10, 11)
# les mesures que le juge de la comparaison suit (outils/comparer.py, SUIVIS)
MESURES_SUIVIES = ("trades_par_jour", "gagnants_par_jour", "win_rate", "part_journees_gagnantes", "perte_max", "gain_jour_sans_5pct_meilleurs_jours_pb")
RECULS_MAX = 3                                       # mesures annoncées en recul dans un tour : au-delà, c'est un permis général
# étapes sans liste d'ordres : juges que la machine sait lancer -> (ce que leur rapport doit dire, où il est écrit, étapes où ils
# prouvent quelque chose). Rapport : « --sortie » = la machine choisit le fichier ; sinon sa place fixe ; None = le juge n'en écrit
# pas, son code de retour suffit. Les autres juges ne rendent pas de verdict par leur commande, ou ne jugent qu'un champion
# (outils/reproduire.py : ces étapes n'en ont pas).
JUGES_LANCES = {
    "outils/calibrer_moteur.py": (("_ensemble", "ok", True), "rapports/etape1/calibrage_moteur.json", (1,)),
    "outils/verif_mt5.py": (("statut", "IDENTIQUE"), "rapports/etape1/verif_mt5_rejeu.json", (1, 9)),      # sa sortie par défaut : il ne fait l'essai complet que là
    "outils/tests_pieges.py": (("tous_attrapes", True), "rapports/etape1/pieges.json", (1,)),
    "outils/qualite_donnees.py": (("verdict", "OK"), "rapports/etape1/qualite_donnees.json", (1,)),
    "labo/mesures/niveau_prudent.py": (("conforme", True), "rapports/etape1/niveau_prudent.json", (1,)),
    "outils/causalite.py": (("causal", True), "--sortie", (9,)), "outils/temoin.py": (("bat_le_hasard", True), "--sortie", (9,)),
    "outils/rejouer_ticks.py": (("tient_au_tick", True), "--sortie", (9,)), "outils/stabilite.py": (("stable", True), "--sortie", (9,)),
    "outils/porte.py": (("franchie", True), "rapports/portes/porte_{etape}.json", (1, 9, 10, 11)),
    "outils/verdict_final.py": (("verdict", "VALIDÉ"), "--sortie", (10,)), "outils/verifier_livraison.py": (None, None, (11,))}
AVEC_ETAPE = ("outils/causalite.py", "outils/temoin.py", "outils/rejouer_ticks.py", "outils/stabilite.py")            # juges qui demandent --etape
PREMIERE_ETAPE_NOTEE = 2                             # la seule qui n'a aucun champion avant elle
PETITS_MOTS = frozenset("le la les un une des de du au aux et ou en the of and bis ter version variante essai test encore "
                        "nouveau nouvelle nouvel v n no numero new suite final finale modifie modifiee ameliore amelioree corrige corrigee "
                        "optimise optimisee deuxieme troisieme".split())
NOMBRES = frozenset("deux trois quatre cinq six sept huit neuf dix onze douze quinze vingt trente quarante soixante cent "
                    "ii iii iv vi vii viii ix".split())
UNITES = frozenset("min mn m minute h heure s sec seconde j jour pt point pb tick pct e er ere eme nd nde".split())
UNITES_DE_TEMPS = frozenset("m1 m2 m3 m5 m10 m15 m30 h1 h2 h4 d1".split())
# un indice, une seule écriture : noms du broker, des sources de données (labo/config/couts.json) et noms courants
INDICES = {nom: indice for indice, noms in {
    "nas100": "ustec us100 nq100 nasdaq nasdaq100", "us500": "spx500 sp500 spx", "us30": "dj30 dowjones", "ger40": "ger30 de30 de40 dax dax30 dax40",
    "uk100": "ftse ftse100", "fra40": "fr40 cac cac40", "eustx50": "stoxx50 eu50 eurostoxx50", "aus200": "asx200", "jp225": "jpn225 nikkei nikkei225",
    "hk50": "hsi50", "neth25": "aex25", "e35": "spn35 es35 ibex35", "ca60": "", "us2000": "russell2000"}.items() for nom in (indice, *noms.split())}
# vrais mots à une lettre l'un de l'autre, relevés dans docs/ : ce ne sont pas des fautes de frappe
MOTS_VOISINS = frozenset(frozenset(x.split("/")) for x in ("contre/centre interieur/inferieur interieure/inferieure precision/prevision panier/palier atteinte/attente "
                                                           "faible/fiable retenue/revenue marque/manque").split())
MOTIF_DE_LA_BOUCLE = re.compile(r"tour (\d+), liste ([0-9a-f]{12}) : ")         # écrit par `_juger_candidat` seulement
LETTRES_FAUTE = 6                                    # une faute de frappe est tolérée dans un mot d'au moins 6 lettres


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sans_ligature(txt: str) -> str:
    return re.sub("[œŒ]", "oe", re.sub("[æÆ]", "ae", txt))


def _autre_alphabet(txt: str) -> bool:
    """Vrai si une lettre n'est pas latine : un « с » cyrillique dans « cassure » en ferait un autre nom, sans se voir."""
    return any(c.isalpha() and not c.isascii() for c in unicodedata.normalize("NFKD", _sans_ligature(txt)))


def _norme(txt: str) -> str:
    t = unicodedata.normalize("NFKD", _sans_ligature(txt)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def cle_nom(txt: str) -> tuple[str, ...]:
    """Ce qui reste d'un nom sans casse, accents, nombres et leur unité, ponctuation, petits mots, pluriels, répétition ni ordre
    des mots. Les indices et les unités de temps restent (« US30 », « M15 »). Une lettre seule n'est retirée que devant un autre
    mot (« stop à 12 », mais « famille A » garde son A)."""
    t = re.sub(r"\bs p ?500\b", "us500", _norme(txt)).replace("dow jones", "dowjones").replace("euro stoxx", "eurostoxx")
    t = re.sub(r"\b([a-z]+) ([0-9]+)\b", lambda x: x.group(1) + x.group(2) if x.group(1) + x.group(2) in INDICES                      # « US 500 », « M 15 »
               or (x.group(1) in ("m", "h") and x.group(1) + x.group(2) in UNITES_DE_TEMPS) else x.group(), t)
    brut = re.sub(r"\b(?:[a-z] ){2,}[a-z]\b", lambda x: x.group().replace(" ", ""), t).split()                # « O.R.B. » = « orb »
    mots = []
    for i, m in enumerate(brut):
        if m in INDICES or m in UNITES_DE_TEMPS:
            mots.append(INDICES.get(m, m))
            continue
        if m in NOMBRES:
            continue
        nombre = bool(re.search("[0-9]", m)) or (i > 0 and (brut[i - 1].isdigit() or brut[i - 1] in NOMBRES))
        m = re.sub(r"[0-9]+", "", m)
        if m in PETITS_MOTS or (m in ("a", "d", "l", "y") and i + 1 < len(brut)):
            continue
        m = re.sub(r"[sx]+$", "", m) if len(m) >= 4 else m
        if nombre and m in UNITES:
            continue
        if m:
            mots.append(m)
    return tuple(sorted(set(mots)))


def _une_faute(a: str, b: str) -> bool:
    """Vrai si les deux mots sont égaux à une lettre ajoutée, retirée, changée, ou à deux lettres voisines inversées près.
    La première lettre ne compte pas comme une faute (entrée / rentrée, barrière / arrière), ni un chiffre, ni un vrai mot voisin."""
    if a == b:
        return True
    if min(len(a), len(b)) < LETTRES_FAUTE or abs(len(a) - len(b)) > 1 or a[0] != b[0] or not (a + b).isalpha() or frozenset((a, b)) in MOTS_VOISINS:
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:] \
        or (a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])


def meme_nom(a: str, b: str) -> bool:
    """Vrai si deux noms de famille ou d'approche sont identiques ou quasi identiques."""
    x, y = cle_nom(a), cle_nom(b)
    if _norme(a) == _norme(b) or x == y:
        return True
    if _norme(a).replace(" ", "") == _norme(b).replace(" ", ""):
        return True                                  # « pull back » et « pullback »
    if len(x) != len(y):
        return False
    reste = list(y)
    for m in x:
        proche = m if m in reste else next((z for z in reste if _une_faute(m, z)), None)
        if proche is None:
            return False
        reste.remove(proche)
    return True


def _ecrit(txt: str | None) -> bool:
    """Une raison écrite : au moins RAISON_MIN caractères et trois mots différents, sans compter la ponctuation ni les lettres seules."""
    n = _norme(txt) if isinstance(txt, str) else ""
    return len(n) >= RAISON_MIN and len({m for m in n.split() if len(m) > 1}) >= MOTS_MIN


def _verdict(txt: str) -> str:
    n = _norme(txt)
    for v in VERDICTS:
        if n and (_norme(v) == n or _norme(v).split()[0] == n.split()[0]):
            return v
    raise SystemExit(f"verdict inconnu : {txt!r} (attendu : {', '.join(VERDICTS)})")


def _lire_fichier(chemin: Path) -> str | None:
    """Texte d'un fichier de la machine (None s'il n'existe pas). Le verrou des essais est tenu pendant que git change de branche :
    le prendre pour lire évite de voir un journal absent."""
    from outils import essais
    with essais._verrou(lecture=True):
        return chemin.read_text(encoding="utf-8") if chemin.exists() else None


def lire_journal() -> list[dict]:
    tours = []
    for i, ligne in enumerate((_lire_fichier(JOURNAL) or "").split("\n"), start=1):
        if not ligne.strip():
            continue
        try:
            t = json.loads(ligne)
        except (ValueError, RecursionError):
            t = None
        defaut = _defaut_du_tour(t)
        if defaut:
            raise ValueError(f"journal des boucles abîmé, ligne {i} : {defaut} ; le remettre depuis git")
        tours.append(t)
    return tours


def _entier(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= 1


def _defaut_du_tour(t) -> str | None:
    """Ce qui rend une ligne du journal inutilisable (None si elle est bonne)."""
    if not isinstance(t, dict):
        return "ce n'est pas un tour écrit en JSON"
    if not _entier(t.get("id")) or not _entier(t.get("etape")) or t["etape"] > 11:
        return "identifiant ou étape illisible"
    if not all(isinstance(t.get(k), str) for k in ("famille", "approche", "debut")):
        return "famille, approche ou date d'ouverture absente"
    if t.get("verdict") not in (None, *VERDICTS):
        return f"verdict inconnu {str(t['verdict'])[:30]!r}"
    if t.get("nb_essais_lus") is not None and (not isinstance(t["nb_essais_lus"], int) or isinstance(t["nb_essais_lus"], bool)):
        return "nombre d'essais lus illisible"
    vus = t.get("jugements") or []
    if not isinstance(t.get("indice"), (str, type(None))):
        return "indice illisible"
    if not isinstance(t.get("reculs_annonces"), (dict, str, type(None))) or not isinstance(t.get("juge_lance"), (dict, type(None))):
        return "annonce des reculs ou juge lancé illisible"
    if not isinstance(vus, list) or not all(isinstance(x, dict) and all(isinstance(x.get(k), str) for k in ("empreinte", "decision", "quand")) for x in vus):
        return "jugements illisibles"
    return None


_FIL = threading.RLock()                             # un seul fil du programme à la fois
_TENU = {"fois": 0}                                  # combien de fois ce programme tient le verrou


@contextlib.contextmanager
def _verrou():
    """Un seul programme à la fois lit puis réécrit le journal des boucles et l'état des champions. Le verrou porte sur le
    dossier du projet : il survit aux changements de branche, n'ajoute aucun fichier et tombe tout seul si le programme
    s'arrête. Il peut être repris par celui qui le tient. Le verrou des essais se prend après celui-ci, jamais avant."""
    with _FIL:
        f = None if _TENU["fois"] else os.open(RACINE, os.O_RDONLY)
        try:
            if f is not None:
                fcntl.flock(f, fcntl.LOCK_EX)
            _TENU["fois"] += 1
            try:
                yield
            finally:
                _TENU["fois"] -= 1
        finally:
            if f is not None:
                os.close(f)


def _remplacer(chemin: Path, texte: str) -> None:
    from outils import essais
    chemin.parent.mkdir(parents=True, exist_ok=True)
    essais.remplacer(chemin, texte.encode("utf-8"))


def _ecrire_journal(tours: list[dict]) -> None:
    """À appeler sous le verrou, avec un journal lu sous ce même verrou."""
    _remplacer(JOURNAL, "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tours))


def _inscrire_tour(tour: dict) -> None:
    """Écrit un tour dans le journal RELU à l'instant : un autre tour ouvert ou fermé pendant un long calcul n'est pas perdu."""
    with _verrou():
        _ecrire_journal([tour if t["id"] == tour["id"] else t for t in lire_journal()])


def lire_etat() -> dict:
    """Les champions en place ; ValueError si le fichier existe mais ne peut pas être lu en entier."""
    texte = _lire_fichier(ETAT)
    if texte is None:
        return {"champions": {}}
    try:
        etat = json.loads(texte)
    except (ValueError, RecursionError):
        etat = None
    champions = etat.get("champions") if isinstance(etat, dict) else None
    bon = isinstance(champions, dict) and all(
        isinstance(c, dict) and all(isinstance(c.get(k), str) for k in ("table", "sha256", "empreinte_table")) and isinstance(c.get("periode"), list)
        and isinstance(c.get("score"), (int, float)) and isinstance(c.get("reference") or {}, dict) for c in champions.values())
    if not bon:
        raise ValueError(f"état des champions abîmé ({ETAT.name}) : le remettre depuis git")
    return etat


def _ecrire_etat(e: dict) -> None:
    """À appeler sous le verrou, avec un état lu sous ce même verrou."""
    _remplacer(ETAT, json.dumps(e, indent=1, ensure_ascii=False))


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
    for nom, txt in (("famille", famille), ("approche", approche)):
        if _autre_alphabet(txt):
            refus.append(f"{nom} « {txt} » : une lettre n'est pas de l'alphabet latin.")
        elif not cle_nom(txt):
            refus.append(f"{nom} « {txt} » : aucun mot ne dit de quoi il s'agit.")
    if refus:
        return refus
    deja = [t for t in tours if t["etape"] == etape]
    clos = _clos(tours, etape)
    autre = next((t for t in deja if meme_nom(t["famille"], famille) and _norme(t["famille"]) != _norme(famille)), None)
    if autre and not any(_norme(t["famille"]) == _norme(famille) for t in deja):
        voisins = cle_nom(famille) != cle_nom(autre["famille"]) and _norme(famille).replace(" ", "") != _norme(autre["famille"]).replace(" ", "")
        if not (voisins and _ecrit(changement)):
            refus.append(f"famille « {famille} » quasi identique à « {autre['famille']} » (tour {autre['id']}) : reprendre ce nom exact, "
                         + ("ou écrire en quoi ce sont deux idées différentes (--changement)." if voisins else "ou une famille vraiment différente."))
    if changement is not None and not _ecrit(changement):
        refus.append(f"--changement : écrire en au moins {RAISON_MIN} caractères et {MOTS_MIN} mots différents ce qui a changé d'important.")
        changement = None
    memes = [t for t in deja if meme_nom(t["approche"], approche)]
    if changement and any(t.get("changement") and _norme(t["changement"]) == _norme(changement) for t in memes):
        refus.append("--changement : cette phrase a déjà servi pour cette approche ; dire ce qui a changé DEPUIS.")
        changement = None
    if not changement:
        for verdicts, maxi, mot in ((ECHECS, MAX_ECHECS_IDENTIQUES, "échecs identiques"), (("PANNE",), MAX_PANNES_IDENTIQUES, "pannes")):
            identiques = [t for t in memes if t.get("verdict") in verdicts]
            if len(identiques) >= maxi:
                refus.append(f"approche interdite : déjà {len(identiques)} {mot} (tours {[t['id'] for t in identiques]}). "
                             f"Changer d'approche, ou préciser --changement.")
        if memes and not any(_norme(t["approche"]) == _norme(approche) for t in memes):
            refus.append(f"approche « {approche} » quasi identique à « {memes[-1]['approche']} » (tour {memes[-1]['id']}) : reprendre ce nom "
                         f"exact, ou écrire ce qui change (--changement).")
    ailleurs = sorted({t["etape"] for t in tours if not t.get("verdict") and t["etape"] != etape})
    if ailleurs:
        refus.append(f"un tour est encore ouvert à l'étape {ailleurs[0]} : le fermer d'abord (les essais se rangent dans l'étape du tour ouvert).")
    derniers = [t for t in clos if t["verdict"] not in ("PANNE", DEPART)][-TOURS_SANS_PROGRES:]
    if len(derniers) == TOURS_SANS_PROGRES and all(meme_nom(t["famille"], famille) for t in derniers) \
            and all(t["verdict"] != "AMÉLIORÉ" for t in derniers):
        refus.append(f"plus de progrès dans la famille « {famille} » ({TOURS_SANS_PROGRES} tours sans amélioration) : "
                     f"une autre famille d'idées est imposée.")
    return refus


# ------------------------------------------------------------------ git : ce qui a changé pendant un tour
def _depot() -> bool:
    """Vrai si le dossier du projet est la racine d'un dépôt git qui a au moins un commit."""
    haut = _git("rev-parse", "--show-toplevel", verifier=False)
    return bool(haut) and Path(haut).resolve() == RACINE.resolve() and bool(_git("rev-parse", "--verify", "HEAD", verifier=False))


def _liste_git(*args: str) -> list[str]:
    return [x for x in _git(*args).split("\0") if x]


def _surveille(chemin: str) -> bool:
    return not chemin.startswith("rapports/") and chemin != "docs/IDEES.md"


def _modifies() -> dict[str, str | None]:
    """Fichiers suivis qui diffèrent du dernier commit, avec leur empreinte (None : effacé)."""
    noms = [x for x in _liste_git("diff", "--name-only", "--no-renames", "-z", "HEAD") if _surveille(x)]
    return {x: _sha256(RACINE / x) if (RACINE / x).is_file() else None for x in noms}


def _non_suivis() -> dict[str, str | None]:
    """Fichiers que git ne suit pas et n'ignore pas, avec leur empreinte."""
    noms = [x for x in _liste_git("ls-files", "--others", "--exclude-standard", "-z") if _surveille(x)]
    return {x: _sha256(RACINE / x) if (RACINE / x).is_file() else None for x in noms}


def _changements_non_annules(tour: dict) -> tuple[list[str], list[str], list[str]]:
    """(fichiers suivis changés et non enregistrés, fichiers non suivis apparus ou changés, fichiers changés par des commits)
    depuis l'ouverture du tour."""
    depart = tour.get("etat_git")
    if not depart or not _depot():
        return [], [], []
    libres = _non_suivis() if "non_suivis" in depart else {}
    avant, apres = {**depart.get("non_suivis", {}), **depart["modifies"]}, {**libres, **_modifies()}
    fichiers = sorted(x for x in {*avant, *apres} if (x in avant) != (x in apres) or avant.get(x) != apres.get(x))
    gardes = {t["id"] for t in lire_journal() if t.get("verdict") in ("AMÉLIORÉ", DEPART)}
    commits = set()
    for ligne in _git("log", "--first-parent", "--format=%H %P%x09%s", f"{depart['commit']}..HEAD").splitlines():
        sommets, sujet = ligne.split("\t", 1)
        fusion = re.match(r"Tour (\d+) gardé", sujet)
        if fusion and int(fusion.group(1)) in gardes and len(sommets.split()) == 3:
            continue                                 # la fusion d'un autre tour, gardé par la machine
        h = sommets.split()[0]
        commits.update(x for x in _liste_git("diff-tree", "-r", "-m", "--first-parent", "--no-commit-id", "--name-only", "--no-renames", "-z", h)
                       if not x.startswith(("rapports/", "docs/")))
    # un fichier changé puis remis par un autre commit est annulé
    commits = {x for x in commits if _git("rev-parse", "-q", "--verify", f"{depart['commit']}:{x}", verifier=False)
               != _git("rev-parse", "-q", "--verify", f"HEAD:{x}", verifier=False)}
    fichiers = [x for x in fichiers if x not in commits]
    neufs = [x for x in fichiers if x in libres or x in depart.get("non_suivis", {})]
    return [x for x in fichiers if x not in neufs], neufs, sorted(commits)


def _ignores_modifies(debut: str) -> list[str]:
    """Fichiers ignorés par git (hors donnees/ et caches de Python) écrits depuis l'ouverture du tour."""
    if not _depot():
        return []
    t0 = calendar.timegm(_dt.datetime.strptime(debut, "%Y-%m-%dT%H:%M:%SZ").timetuple())
    vus = []
    for x in _liste_git("ls-files", "--others", "--ignored", "--exclude-standard", "-z"):
        if x.startswith("donnees/") or "__pycache__/" in x:
            continue
        try:
            s = (RACINE / x).lstat()
        except OSError:
            continue
        if max(s.st_mtime, s.st_ctime) >= t0:        # ctime : la date d'un fichier copié ou antidaté reste celle de l'écriture
            vus.append(x)
    return sorted(vus)


def _refus_propre(f):
    """Une entrée mal formée, un fichier illisible ou un journal abîmé donne un refus lisible, code 4, jamais un plantage."""
    @functools.wraps(f)
    def g(a) -> int:
        try:
            return f(a)
        except (OSError, ValueError, RecursionError) as e:
            print("REFUS :", e)
            return 4
    return g


def _annonce_des_reculs(a) -> tuple[str | None, dict | None]:
    """Mesures qui ont le droit de reculer pendant ce tour, et la raison. Renvoie (refus ou None, annonce ou None)."""
    raison, mesures = getattr(a, "reculs_acceptes", None), getattr(a, "mesures_en_recul", None)
    if raison is None and not mesures:
        return None, None
    if not isinstance(mesures, (list, tuple)) or not mesures or not all(isinstance(m, str) and m in MESURES_SUIVIES for m in mesures):
        return f"--mesures-en-recul : le nom exact des mesures qui ont le droit de reculer est exigé ({', '.join(MESURES_SUIVIES)}).", None
    if len(set(mesures)) > RECULS_MAX:
        return f"--mesures-en-recul : {RECULS_MAX} mesures au plus par tour ; au-delà, ce n'est plus une annonce mais un permis général.", None
    sans_noms = _norme(raison) if isinstance(raison, str) else ""
    for m in MESURES_SUIVIES:
        sans_noms = sans_noms.replace(_norme(m), " ")
    if not _ecrit(sans_noms):
        return (f"--reculs-acceptes : dire pourquoi ce recul est le prix voulu de l'idée (au moins {RAISON_MIN} caractères et {MOTS_MIN} mots "
                f"différents, sans compter le nom des mesures)."), None
    return None, {"mesures": sorted(set(mesures)), "raison": raison.strip()}


def _empreinte_ouverture(tour: dict) -> str:
    """Empreinte de ce qui a été écrit à l'ouverture du tour, et que rien ne doit changer ensuite."""
    ecrit = {k: tour.get(k) for k in ("id", "etape", "idee", "famille", "approche", "pari", "abandon_si", "changement", "reculs_annonces", "debut",
                                      "branche", "branche_principale", "sans_branche", "etat_git")}
    if tour.get("indice") is not None:               # absent : même empreinte qu'un tour ouvert avant que l'indice existe
        ecrit["indice"] = tour["indice"]
    return hashlib.sha256(json.dumps(ecrit, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _ouvertures(lignes: list[dict]) -> dict[int, tuple[int, str]]:
    """Par tour : (place de son ouverture dans le compteur des essais, empreinte de ce qu'il annonçait)."""
    return {x["tour"]: (i, x["empreinte"]) for i, x in enumerate(lignes) if x["genre"] == "ouverture"}


@_refus_propre
def cmd_ouvrir(a) -> int:
    with _verrou():                                  # deux tours ouverts au même instant ne reçoivent pas le même numéro
        return _ouvrir(a)


def _ouvrir(a) -> int:
    from outils import essais, score
    essais.etape_valide(a.etape)
    lus = essais.exiger_rien_perdu()                 # un tour dont les essais ne pourraient pas être comptés ne s'ouvre pas
    tours = lire_journal()
    refus = controles_ouverture(tours, a.etape, a.famille, a.approche, a.changement)
    if refus:
        for r in refus:
            print("REFUS :", r)
        return 4
    if not a.pari or not a.abandon:
        print("REFUS : le pari (--pari) et la condition d'abandon (--abandon) s'écrivent avant le test.")
        return 4
    refus, reculs = _annonce_des_reculs(a)
    if refus:
        print("REFUS :", refus)
        return 4
    compte = score.compte_de(getattr(a, "indice", None))          # indice inconnu : refus
    en_place = champion_de_depart(lire_etat(), a.etape)[0] if a.etape not in ETAPES_SANS_SCORE else None
    nid = 1 + max([t["id"] for t in tours] + list(_ouvertures(essais.lire())), default=0)
    branche = None
    principale = None
    etat_git = {"commit": _git("rev-parse", "HEAD"), "modifies": _modifies(), "non_suivis": _non_suivis()} if _depot() else None
    if not a.sans_branche:
        principale = _git("rev-parse", "--abbrev-ref", "HEAD")
        if principale.startswith("exp/"):
            print(f"REFUS : un tour est déjà en cours sur la branche {principale} ; fermez-le d'abord.")
            return 4
        en_cours = sorted({**etat_git["modifies"], **etat_git["non_suivis"]}) if etat_git else []
        if en_cours:
            print(f"REFUS : du travail n'est pas enregistré dans git ({', '.join(en_cours[:8])}{', ...' if len(en_cours) > 8 else ''}) : un tour raté "
                  f"l'emporterait avec sa branche. L'enregistrer d'abord, ou ouvrir le tour avec --sans-branche.")
            return 4
        branche = f"exp/e{a.etape}-t{nid:03d}"
        _git("checkout", "-q", "-b", branche)
    tour = {"id": nid, "etape": a.etape, "idee": a.idee, "famille": a.famille, "approche": a.approche,
            "pari": a.pari, "abandon_si": a.abandon, "changement": a.changement, "reculs_annonces": reculs, "debut": _maintenant(),
            "branche": branche, "branche_principale": principale, "sans_branche": a.sans_branche,
            "etat_git": etat_git, **compte, "nb_essais_lus": lus, "temoin_des_essais": True, "verdict": None}
    _ecrire_journal([*tours, tour])
    try:
        essais.inscrire_ouverture(a.etape, nid, _empreinte_ouverture(tour))
    except (OSError, ValueError):                    # pas de tour sans trace de ce qu'il annonçait
        _ecrire_journal(tours)
        raise
    print(f"TOUR {nid} OUVERT (étape {a.etape}, famille « {a.famille} »)" + (f" sur la branche {branche}" if branche else ""))
    if en_place and en_place.get("indice") and compte["indice"] is None:
        print(f"NOTE : le champion en place est sur l'indice {en_place['indice']} et ce tour n'en a pas : aucune liste d'ordres n'y sera jugée. "
              f"Pour en juger une, fermer ce tour et en ouvrir un avec --indice.")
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
        lues = json.loads((RACINE / a.periodes).read_text(encoding="utf-8"))
        if not isinstance(lues, list) or not lues or not all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in lues):
            raise ValueError(f"période mal formée dans {a.periodes} : une liste [[\"début\", \"fin\"], ...] est attendue.")
        return lues
    if getattr(a, "periode", None) and a.periode[0] and a.periode[1]:
        return [a.periode[0], a.periode[1]]
    return champion.get("periode") if champion else None


def _vers_periode(p):
    """Forme attendue par outils/score.py : une paire (début, fin) ou une liste de paires."""
    if p and isinstance(p[0], str):
        return (p[0], p[1])
    return [tuple(x) for x in p]


def _etat_fichier(chemin: Path) -> tuple | None:
    try:
        x = chemin.stat()
    except OSError:
        return None
    return x.st_mtime_ns, x.st_size, x.st_ino


def _etat_du_projet() -> str | None:
    """Empreinte du contenu du projet (hors rapports/ et docs/IDEES.md), enregistré dans git ou non ; None hors d'un dépôt."""
    if not _depot():
        return None
    contenu = {x.split("\t", 1)[1]: x.split()[1] for x in _liste_git("ls-files", "-s", "-z") if _surveille(x.split("\t", 1)[1])}
    for x, sha in {**_modifies(), **_non_suivis()}.items():
        contenu.pop(x, None)
        if sha and "__pycache__/" not in x:
            contenu[x] = _git("hash-object", "--", x)
    return hashlib.sha256(json.dumps(contenu, sort_keys=True).encode("utf-8")).hexdigest()


def _commande_du_juge(commande: str | None, rapport: str | None, etape: int) -> tuple[str, list[str], str | None]:
    """(script, arguments, place fixe de son rapport ou « --sortie » ou None) ; ValueError si ce juge ne peut rien prouver ici."""
    from outils import empreintes
    mots = shlex.split(commande) if isinstance(commande, str) else []
    if not mots:
        raise ValueError("le juge à lancer est exigé (--juge \"outils/....py ses arguments\") : un fichier présenté n'est pas une preuve")
    script, arguments = mots[0], mots[1:]
    possibles = sorted(j for j, (_, _, etapes) in JUGES_LANCES.items() if etape in etapes)
    if script not in empreintes.JUGES or script not in possibles:
        raise ValueError(f"{script} n'est pas un juge figé qui prouve quelque chose à l'étape {etape} ({', '.join(possibles)})")
    if not (RACINE / script).is_file():
        raise ValueError(f"juge introuvable ({script})")
    if script == "outils/porte.py" and arguments != [str(etape)]:
        raise ValueError(f"la porte à lancer est celle de l'étape du tour (\"outils/porte.py {etape}\")")
    for i, x in enumerate(arguments):
        option, _, valeur = x.partition("=")
        if len(option) > 2 and "--sortie".startswith(option):          # argparse accepte aussi un début de nom
            raise ValueError("--sortie : la machine choisit elle-même le fichier où ce juge écrit ; ne pas le donner")
        if script in AVEC_ETAPE and len(option) > 2 and "--etape".startswith(option) and (valeur or "".join(arguments[i + 1:i + 2])) != str(etape):
            raise ValueError(f"--etape : ce tour est à l'étape {etape}, le juge ne peut pas être lancé pour une autre")
    place = JUGES_LANCES[script][1]
    place = place.format(etape=etape) if place else None
    if rapport and rapport != place:
        raise ValueError("--rapport : " + ("ce juge n'écrit pas de rapport" if place is None else f"ce juge écrit dans {place}" if place != "--sortie"
                                           else "la machine choisit elle-même le fichier où ce juge écrit") + " ; ne pas en présenter un autre")
    return script, arguments + (["--etape", str(etape)] if script in AVEC_ETAPE else []), place


def _lancer_juge(commande: str | None, rapport: str | None, tour: dict) -> tuple[str | None, dict | None]:
    """Étapes sans liste d'ordres : la machine lance elle-même le juge nommé et ne croit que son code de retour et le rapport
    qu'il vient d'écrire. Renvoie (refus ou None, ce qui va au journal). Un fichier présenté n'est jamais cru."""
    from outils import empreintes
    try:
        script, arguments, place = _commande_du_juge(commande, rapport, tour["etape"])
    except ValueError as e:
        return str(e), None
    registre = RACINE / empreintes.REGISTRE.relative_to(empreintes.RACINE)
    if os.path.lexists(registre):                    # avant le premier gel, il n'y a rien à comparer
        gel = empreintes.verifier(RACINE, registre)
        if not gel["intacts"]:
            return f"les juges ne sont pas ceux qui ont été gelés ({', '.join(gel['ecarts'][:5])}) : aucun verdict n'est cru", None
    projet = _etat_du_projet()
    servi = next((t["id"] for t in lire_journal() for x in [t.get("juge_lance") or {}] if t.get("verdict") == "AMÉLIORÉ"
                  and (x.get("juge"), x.get("arguments"), x.get("projet")) == (script, arguments, projet)), None)
    if servi:
        return f"ce juge, avec ces arguments, a déjà servi au tour {servi} et rien n'a changé dans le projet depuis : ce n'est pas un progrès de plus", None
    trace = DOSSIER / "juges" / f"t{tour['id']:03d}.json"
    with tempfile.TemporaryDirectory(prefix="scalpia_juge_") as neuf:
        chemin = Path(neuf) / "rapport.json" if place == "--sortie" else RACINE / place if place else None
        avant, t0, quand = _etat_fichier(chemin) if chemin else None, time.monotonic(), _maintenant()
        r = subprocess.run([sys.executable, str(RACINE / script), *arguments, *(["--sortie", str(chemin)] if place == "--sortie" else [])], cwd=RACINE,
                           capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL)
        octets = chemin.read_bytes() if chemin and _etat_fichier(chemin) not in (None, avant) else None                 # lu une seule fois
    copie = trace.with_name(f"t{tour['id']:03d}_rapport.json") if octets is not None else None
    vu = {"juge": script, "arguments": arguments, "sha256_juge": _sha256(RACINE / script), "projet": projet, "code": r.returncode, "quand": quand,
          "duree_s": round(time.monotonic() - t0, 1), "ecrit_dans": place, "rapport": str(copie.relative_to(RACINE)) if copie else None,
          "sha256_rapport": hashlib.sha256(octets).hexdigest() if copie else None, "dit": (r.stdout + r.stderr)[-4000:]}
    _remplacer(trace, json.dumps(vu, indent=1, ensure_ascii=False))
    if copie:
        from outils import essais
        essais.remplacer(copie, octets)
    vu["trace"] = str(trace.relative_to(RACINE))
    if r.returncode != 0:
        return f"le juge {script} ne dit pas « bon » (code {r.returncode} : {' '.join((r.stdout + r.stderr).split())[-200:]})", vu
    if not place:
        return None, vu
    if octets is None:
        return f"le juge {script} n'a pas écrit son rapport pendant ce lancement", vu
    *cles, valeur = JUGES_LANCES[script][0]
    try:
        x = json.loads(octets)
        for c in cles:
            x = x[c]
    except (ValueError, KeyError, TypeError, RecursionError):
        x = None
    if type(x) is not type(valeur) or x != valeur:
        return f"le rapport que le juge {script} vient d'écrire ne dit pas « {'.'.join(cles)} = {valeur} » mais {x!r}", vu
    return None, vu


def _lire_liste(chemin: Path):
    """Lit une liste d'ordres ; ValueError si le fichier n'en est pas une."""
    from outils import score
    try:
        tr = score.lire_table(chemin)
        return tr, score.empreinte_table(tr)
    except Exception as e:  # noqa: BLE001 — pandas et pyarrow lèvent des erreurs très diverses sur un fichier abîmé
        raise ValueError(f"liste d'ordres illisible ({chemin.name}) : {type(e).__name__} {e}") from None


def champion_de_depart(etat: dict, etape: int) -> tuple[dict | None, int | None]:
    """Champion à battre dans une étape : le sien, sinon celui de l'étape précédente la plus proche. (champion, son étape)."""
    for n in range(etape, PREMIERE_ETAPE_NOTEE - 1, -1):
        if etat["champions"].get(str(n)):
            return etat["champions"][str(n)], n
    return None, None


def protocoles(racine: Path | None = None) -> dict[str, tuple[str, str]]:
    """{« long » ou « court » : (début, fin exclue)} : les fenêtres jugées, lues dans PERIODES_JUGEES ; ValueError si le fichier est abîmé."""
    try:
        lus = json.loads((Path(racine or RACINE) / PERIODES_JUGEES).read_text(encoding="utf-8"))["protocoles"]
        res = {k: (str(lus[k]["debut"]), str(lus[k]["fin"])) for k in ("long", "court")}
    except (OSError, KeyError, TypeError, ValueError, RecursionError) as e:
        raise ValueError(f"{PERIODES_JUGEES} absent ou illisible : {type(e).__name__} {e}") from None
    return res


def protocole_de(periode, racine: Path | None = None) -> str | None:
    """Le protocole dont cette période couvre exactement les journées ; None si c'est une autre fenêtre."""
    from outils import score
    jours = list(score.journees(_vers_periode(periode)))
    return next((k for k, x in protocoles(racine).items() if list(score.journees(x)) == jours), None)


def historique_court(indice: str, racine: Path | None = None) -> bool:
    """Vrai si les ticks de l'indice ne remontent pas au début du protocole long : il n'a alors que le protocole court. Lu dans les
    noms des mois présents (gelés avec les données) ; sans aucun mois, l'historique n'est pas prouvé long."""
    from labo import couts, horaires
    from labo.donnees import acces
    nom, debut = horaires.nom_fusion(str(indice)), protocoles(racine)["long"][0]
    mois = [f.stem.replace("_", "-") for s, x in couts.config()["symboles"].items() if x["fusion"] == nom for f in (acces.DOSSIER / "s1" / s).glob("[0-9]*_[0-9]*.npz")]
    return min(mois, default="9999-12") > debut[:7]


def refus_de_fenetre(periode, indice: str | None, racine: Path | None = None, compare_a: str | None = None) -> str | None:
    """Pourquoi cette période ne peut pas être jugée aux étapes 2 à 8 pour cet indice (None : elle le peut). Un indice à historique
    long se juge sur le protocole long ; le court ne lui sert que face à `compare_a`, l'indice à historique court du champion en place."""
    p = protocole_de(periode, racine)
    if p is None:
        return f"la période {periode} n'est aucune des fenêtres fixées d'avance ({', '.join(f'{k} {a} → {b}' for k, (a, b) in protocoles(racine).items())})"
    if p == "long" and indice is not None and historique_court(indice, racine):
        return f"{indice} a un historique court : il n'a que le protocole court"
    if p == "court" and indice is not None and not historique_court(indice, racine) and not (compare_a is not None and historique_court(compare_a, racine)):
        return f"{indice} a un historique long : il se juge sur le protocole long"
    return None


def _refus_de_periode(periode, champion: dict | None, regard: tuple | None) -> str | None:
    """Période mal formée, qui touche le scellé, le contrôle sans regard, ou qui n'est pas celle du champion."""
    from outils import scelle, score
    from outils.temps import debut_journee
    try:
        jours = score.journees(_vers_periode(periode))
    except (TypeError, ValueError, OverflowError, IndexError) as e:
        return f"période refusée : {e}"
    if not len(jours):
        return "période refusée : aucune journée de séance"
    zone = scelle.zone_de_jour(int(jours[-1]))
    if zone == "scelle":
        debut, fin = (int(x) for x in debut_journee([int(jours[0]), int(jours[-1]) + 1]))
        try:
            scelle.verifier(debut, fin, "machine à boucles", regard)          # la tentative est inscrite au registre
        except PermissionError:
            pass
        return "la période touche la zone scellée : elle ne sert jamais à choisir ni à couronner un champion (étape 10 seulement)"
    if zone == "controle" and not regard:
        return "la période touche la zone de contrôle : un regard déclaré est exigé (--regard-controle MOTIF)"
    if champion is not None:
        attendues = score.journees(_vers_periode(champion["periode"]))
        if list(jours) != list(attendues):
            return (f"la période du candidat ({len(jours)} journées) n'est pas celle du champion ({len(attendues)} journées, {champion['periode']}) : "
                    f"le champion n'a pas été testé sur les mêmes journées. Pour changer de période, rejouer d'abord le champion")
    return None


def _fichier_couronne(x: dict, nom: str = "du champion") -> str:
    """Chemin de la liste couronnée : l'original s'il est intact, sinon la copie gardée au couronnement ; ValueError si les deux manquent."""
    for chemin in (x.get("table"), x.get("copie_table")):
        if chemin and (RACINE / chemin).is_file() and _sha256(RACINE / chemin) == x.get("sha256"):
            return chemin
    raise ValueError(f"la liste d'ordres {nom} ({x.get('table')}) est absente ou a changé depuis son couronnement, et sa copie aussi.")


def _liste_du_champion(champion: dict):
    """(liste d'ordres du champion, liste de la référence du score officiel ou None) ; ValueError si l'une est perdue."""
    ref = champion.get("reference") or {}
    autre = ref.get("table") and ref.get("sha256") != champion["sha256"]
    return (_lire_liste(RACINE / _fichier_couronne(champion))[0],
            _lire_liste(RACINE / _fichier_couronne(ref, "du champion de référence"))[0] if autre else None)


def _noter_jugement(tour: dict, infos: dict, empreinte: str, decision: str) -> None:
    """Garde au journal, tout de suite, ce que le juge vient de dire : une fermeture refusée ne l'efface pas."""
    from outils import essais
    jugement = {"empreinte": empreinte, "candidat": infos.get("candidat"), "sha256": infos.get("sha256_candidat"), "indice": infos["indice"],
                "levier_max": infos["levier_max"], "decision": decision, "quand": _maintenant()}
    with _verrou():
        vus = tour["jugements"] = list(_tour_ouvert(tour["id"]).get("jugements") or [])       # un autre programme a pu en ajouter
        rang = next((i for i, x in enumerate(vus) if x["empreinte"] == empreinte), len(vus))
        vus[rang:rang + 1] = [jugement]
        tour["nb_essais_lus"] = essais.total_inscrit()
        _inscrire_tour(tour)


def _tour_ouvert(numero: int) -> dict:
    """Le tour tel qu'il est au journal à cet instant ; ValueError s'il a été fermé entre-temps par un autre programme."""
    t = next((t for t in lire_journal() if t["id"] == numero), None)
    if t is None or t.get("verdict"):
        raise ValueError(f"le tour {numero} a été fermé pendant ce temps par un autre programme ({(t or {}).get('verdict')}) : rien n'est changé")
    return t


def _comparer(a, tour: dict, infos: dict, tr_c, champion: dict, regard: tuple | None) -> dict:
    """Relance le juge de la comparaison contre le champion, garde son rapport et inscrit sa décision au journal."""
    from outils import comparer
    tr_h, tr_r = _liste_du_champion(champion)
    res = comparer.comparer(tr_c, tr_h, _vers_periode(infos["periode"]), tour["etape"], tr_reference=tr_r,
                            score_officiel=champion["score"], regard_controle=regard, tour=tour["id"], indice=infos["indice"],
                            indice_champion=champion.get("indice"), indice_reference=(champion.get("reference") or {}).get("indice"))
    res["entrees"] = {"candidat": a.candidat, "champion": _fichier_couronne(champion), "periode": infos["periode"],
                      "sha256_candidat": infos["sha256_candidat"], "sha256_champion": champion["sha256"],
                      "sha256_reference": (champion.get("reference") or {}).get("sha256") if tr_r is not None else None,
                      "score_officiel": champion["score"]}
    deja = [x["empreinte"] for x in tour.get("jugements") or []]
    rang = deja.index(infos["empreinte_table"]) if infos["empreinte_table"] in deja else len(deja)
    sortie = DOSSIER / "comparaisons" / (f"t{tour['id']:03d}" + (f"_{rang + 1}" if rang else "") + ".json")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    cmp_ = res.get("comparaison") or {}
    infos.update({"comparaison": str(sortie.relative_to(RACINE)), "decision_du_juge": res.get("decision"), "raison_du_juge": res.get("raison"),
                  "mesures_du_juge": {**{k: cmp_.get(k) for k in ("p_valeur", "p_ajustee", "seuil", "rang_dans_l_etape", "variantes_du_candidat",
                                                                  "au_dela_du_bruit", "hors_de_portee", "ecart_croissance_pb")},
                                      "departage": res.get("departage")} if cmp_ else None,
                  "par_departage": bool(res.get("par_departage")), "score_avant": res.get("score_officiel_avant"),
                  "score_apres": res.get("score_officiel"), "score_mesure": (res.get("candidat") or {}).get("score"),
                  "reculs": res.get("reculs", []),
                  "champion_battu": {k: champion.get(k) for k in ("tour", "sha256", "empreinte_table", "copie_table", "periode", "indice")}})
    _noter_jugement(tour, infos, infos["empreinte_table"], str(res.get("decision")))
    return res


def _depart(tour: dict, infos: dict, tr_c, precedent: dict | None, regard: tuple | None) -> str | None:
    """Premier champion d'une étape sans comparaison : première liste de l'étape 2, ou reprise du champion précédent."""
    from outils import essais, score
    sc = score.calculer(tr_c, _vers_periode(infos["periode"]), levier_max=infos["levier_max"], regard_controle=regard)
    if precedent is None:                            # une reprise n'est pas une nouvelle liste : le tour compte, pas la liste
        essais.noter(tour["etape"], f"boucle tour {tour['id']} (point de départ)", 1, sharpes=sc.get("sharpe_jour"), jours=sc.get("n_jours"),
                     empreinte=infos["empreinte_table"], genre="score", tour=tour["id"])
    infos.update({"verdict_du_juge": sc.get("verdict"), "raisons_du_juge": sc.get("raisons", []), "score_mesure": sc.get("score"),
                  "score_avant": None, "score_apres": precedent["score"] if precedent else sc.get("score")})
    infos["reference"] = (precedent or {}).get("reference")
    infos["par_departage"] = bool((precedent or {}).get("par_departage"))
    if sc.get("verdict") != "OK":
        return f"le juge du score refuse le premier champion ({sc.get('verdict')} : {sc.get('raisons', [])[:2]})."
    _noter_jugement(tour, infos, infos["empreinte_table"], "depart")
    return None


def _juger_candidat(a, tour: dict, etat: dict, v: str, premier: bool) -> tuple[str | None, str, dict]:
    """Relance les juges sur la liste d'ordres du candidat. Renvoie (refus ou None, verdict à inscrire, ce qui va au journal)."""
    from outils import essais, score
    etape, infos = tour["etape"], score.compte_de(tour.get("indice"))
    champion, venu_de = champion_de_depart(etat, etape)
    propre = venu_de == etape
    if premier:
        if propre:
            return "--premier alors qu'un champion existe déjà pour cette étape.", v, infos
        if champion is None and etape != PREMIERE_ETAPE_NOTEE:
            return ("aucun champion dans les étapes précédentes : le champion de départ d'une étape vient de l'étape d'avant "
                    f"(le tout premier se déclare à l'étape {PREMIERE_ETAPE_NOTEE})."), v, infos
        if not a.candidat and champion is not None:
            a.candidat = _fichier_couronne(champion)
    if not a.candidat:
        if v in ECHECS:
            return None if _ecrit(a.sans_candidat) else (
                f"un échec sans liste d'ordres demande une raison écrite d'au moins {RAISON_MIN} caractères et {MOTS_MIN} mots différents (--sans-candidat)."), v, infos
        return "« AMÉLIORÉ » exige la liste d'ordres du candidat (--candidat) : le juge est relancé par la machine.", v, infos
    chemin = RACINE / a.candidat
    if not chemin.is_file():
        return f"liste d'ordres introuvable ({a.candidat}).", v, infos
    sha = _sha256(chemin)
    tr_c, empreinte = _lire_liste(chemin)
    infos.update({"candidat": a.candidat, "sha256_candidat": sha, "empreinte_table": empreinte})

    def refuser(raison: str) -> tuple[str, str, dict]:
        """Refus avant la comparaison : la liste présentée est inscrite au compteur avant d'être refusée."""
        essais.noter(etape, f"boucle tour {tour['id']} (candidat refusé avant la comparaison)", 1, empreinte=empreinte, genre="score", tour=tour["id"])
        return raison, v, infos

    reprise = premier and champion is not None and empreinte == champion.get("empreinte_table")
    tours = lire_journal()
    deja = sorted((x["quand"], t["id"], x["decision"]) for t in tours if t["id"] != tour["id"] for x in t.get("jugements") or []
                  if x["empreinte"] == empreinte and x["decision"] not in ("indeterminee", "notee"))
    gagnant_oublie = bool(deja) and deja[-1][2] == "candidat" and empreinte not in _couronnees(tours)
    if deja and not reprise and not gagnant_oublie:
        return refuser(f"cette liste d'ordres a déjà été jugée (tour {deja[-1][1]}) : ce n'est pas un nouvel essai. "
                       f"Un échec peut se fermer sans elle (--sans-candidat).")
    regard = (etape, f"tour {tour['id']}, liste {empreinte[:12]} : {a.regard_controle.strip()}") if str(a.regard_controle or "").strip() else None
    periode = infos["periode"] = _periode(a, champion)
    if not periode:
        return refuser("période absente (--periode DÉBUT FIN ou --periodes fichier.json).")
    refus = _refus_de_periode(periode, champion, regard)
    if refus:
        return refuser(refus + ".")
    if champion is None or premier:                  # la première liste d'une étape fixe la période de toutes les autres
        refus = refus_de_fenetre(periode, infos["indice"])
        if refus:
            return refuser(refus + ".")
    if champion is None:
        if v == "AMÉLIORÉ" and not premier:
            return refuser("aucun champion pour cette étape : le premier se déclare avec --premier.")
        refus = _depart(tour, infos, tr_c, None, regard)
        if premier:
            return refus, DEPART, infos
        _noter_jugement(tour, infos, empreinte, "refuse" if refus else "notee")      # un échec : la liste est notée, rien d'autre
        return None, v, infos
    if champion.get("indice") is not None and infos["indice"] is None:       # noté à 20, un petit indice battrait le champion par son seul levier
        return refuser(f"le champion est sur l'indice {champion['indice']}, le tour a été ouvert sans indice : le levier de la liste est inconnu. "
                       f"Ouvrir un tour avec --indice.")
    if reprise:
        if champion.get("indice") not in (None, infos["indice"]):          # le champion garde l'indice sous lequel il a été couronné
            return refuser(f"le champion repris est sur l'indice {champion['indice']}, le tour est ouvert sur {infos['indice']}.")
        _liste_du_champion(champion)                 # sa liste et celle de sa référence sont intactes
        return _depart(tour, infos, tr_c, champion, regard), DEPART, infos
    lignes = essais.lire()                           # avant la comparaison, qui s'inscrit au compteur
    res = _comparer(a, tour, infos, tr_c, champion, regard)
    avertis = _reculs_annonces(tour, tours, lignes, empreinte, res.get("candidat") or {})
    surprises = [x["mesure"] for x in res.get("reculs") or [] if x["mesure"] not in avertis]
    if res.get("decision") == "candidat" and surprises:
        infos["raison_de_la_fermeture"] = (f"le score monte mais une autre mesure recule sans que l'ouverture du tour l'ait annoncé ({', '.join(surprises)}) : "
                                           f"tout est annulé (§5)")
        _noter_jugement(tour, infos, empreinte, RECUL)
        return None, v if v in ECHECS else "RIEN DE MIEUX", infos
    if v not in ("AMÉLIORÉ", DEPART):
        return None, v, infos
    if res.get("decision") != "candidat":
        return f"le juge ne donne pas le candidat gagnant (décision : {res.get('decision')!r} — {res.get('raison')}).", v, infos
    if res.get("reculs"):
        ici = tour.get("reculs_annonces")
        infos["reculs_acceptes"] = ici["raison"] if isinstance(ici, dict) else "annoncés à l'ouverture du tour où cette liste a été jugée la première fois"
    return None, "AMÉLIORÉ", infos


def _reculs_annonces(tour: dict, tours: list[dict], lignes: list[dict], candidat: str, mesure: dict) -> list[str]:
    """Mesures que l'ouverture du tour a permis de voir reculer. Si cette liste (ou la même stratégie à peine réécrite) a été notée
    ou comparée avant l'ouverture, seule ou parmi les Sharpe d'un banc, à n'importe quelle étape, c'est l'annonce du tour d'alors qui compte : après avoir vu le
    résultat, ce n'est plus une annonce. `lignes` : le compteur des essais avant ce jugement ; `mesure` : ce que le juge en dit."""
    from outils import essais
    ouvertures = _ouvertures(lignes)

    def annonce(t: dict | None, avant: float) -> list[str]:
        """Ce que ce tour annonçait, s'il s'est ouvert avant la ligne `avant` et n'a pas été retouché depuis."""
        place, ecrit = ouvertures.get((t or {}).get("id"), (float("inf"), None))
        annonces = (t or {}).get("reculs_annonces")
        return list(annonces.get("mesures") or []) if isinstance(annonces, dict) and place < avant and ecrit == _empreinte_ouverture(t) else []

    sharpe, jours = mesure.get("sharpe_jour"), mesure.get("n_jours")
    vue = next((i for i, x in enumerate(lignes) if essais.la_meme_liste(x, candidat, sharpe, jours) or essais.dans_le_banc(x, sharpe, jours)), len(lignes))
    if vue > ouvertures.get(tour["id"], (float("inf"), None))[0]:
        return annonce(tour, vue)
    return annonce(next((t for t in tours if t["id"] == lignes[vue].get("tour")), None), vue) if vue < len(lignes) else []


def _couronnees(tours: list[dict]) -> set[str]:
    """Empreintes des listes qui sont, ou ont été, champion d'une étape."""
    return {t.get("empreinte_table") for t in tours if t.get("verdict") in ("AMÉLIORÉ", DEPART)}


def _gagnants_du_tour(tour: dict, etat: dict) -> list[str]:
    """Listes données gagnantes par le juge et jamais couronnées : celles présentées à la boucle pendant ce tour, et celles que
    outils/comparer.py a vues seul, contre le champion en place, pendant ce tour ou hors de tout tour (dites une seule fois)."""
    from outils import essais
    vus = [x["empreinte"] for x in tour.get("jugements") or [] if x["decision"] == "candidat"]       # pas RECUL : ce n'est pas un progrès (§5)
    champion = champion_de_depart(etat, tour["etape"])[0] if tour["etape"] not in ETAPES_SANS_SCORE else None
    if champion:
        tours = lire_journal()
        connus = _couronnees(tours) | {e for t in tours for e in t.get("gagnants_du_juge") or []} \
            | {x["empreinte"] for t in (*tours, tour) for x in t.get("jugements") or [] if x["decision"] == RECUL}
        vus += [e for e in essais.gagnants(tour["etape"], champion["empreinte_table"], tour["id"]) if e not in vus and e not in connus]
    return vus


def _lever_les_marques(tour: dict) -> None:
    """Le gagnant qu'un tour précédent de l'étape avait refusé est maintenant couronné : ce tour ne bloque plus le plateau."""
    tours = lire_journal()                           # sous le verrou de cmd_fermer
    for t in tours:
        if t["etape"] == tour["etape"] and t.get("progres_refuse_par_le_chercheur") and tour["empreinte_table"] in (t.get("gagnants_du_juge") or []):
            t.update({"progres_refuse_par_le_chercheur": False, "progres_couronne_au_tour": tour["id"]})
    _ecrire_journal(tours)


def _garder_copie(infos: dict) -> str:
    """Copie la liste couronnée dans rapports/boucles/champions/, sous le nom de son empreinte."""
    octets = (RACINE / infos["candidat"]).read_bytes()
    if hashlib.sha256(octets).hexdigest() != infos["sha256_candidat"]:
        raise ValueError(f"la liste d'ordres {infos['candidat']} a changé pendant le jugement")
    copie = DOSSIER / "champions" / (infos["sha256_candidat"] + Path(infos["candidat"]).suffix)
    copie.parent.mkdir(parents=True, exist_ok=True)
    copie.write_bytes(octets)
    (copie.parent / ".gitignore").write_text("# les listes couronnées sont suivies par git, même si rapports/ ignore les tables\n!*\n", encoding="utf-8")
    return str(copie.relative_to(RACINE))


def _couronner(tour: dict, infos: dict, ancien: dict | None) -> dict:
    """Inscrit le nouveau champion de l'étape dans etat.json et son repère dans le compteur des essais (rendu : pour le défaire)."""
    from outils import essais
    reference = {"tour": tour["id"], "score": infos["score_apres"], "table": infos["candidat"], "sha256": infos["sha256_candidat"],
                 "copie_table": tour["copie_table"], "indice": infos["indice"]}
    if tour["verdict"] == DEPART:
        reference = infos.get("reference") or reference          # une reprise garde la référence de l'étape précédente
    elif infos["par_departage"]:
        reference = ancien.get("reference") or reference         # une victoire au départage ne déplace pas la référence du score
    etat = lire_etat()
    etat["champions"][str(tour["etape"])] = {
        "tour": tour["id"], "verdict": tour["verdict"], "score": infos["score_apres"], "score_mesure": infos["score_mesure"],
        "rapport": tour["rapport"], "quand": tour["fin"], "idee": tour["idee"], "table": infos["candidat"], "sha256": infos["sha256_candidat"],
        "empreinte_table": infos["empreinte_table"], "copie_table": tour["copie_table"], "periode": infos["periode"],
        "indice": infos["indice"], "levier_max": infos["levier_max"], "par_departage": infos["par_departage"], "reference": reference}
    _ecrire_etat(etat)
    return essais.couronner(tour["etape"], infos["empreinte_table"], par_departage=infos["par_departage"])


def _refus_traces(a, tour: dict, v: str) -> str | None:
    """Un échec sans branche ne se ferme que si ses changements ont été annulés."""
    if tour.get("branche"):
        courant = _git("rev-parse", "--abbrev-ref", "HEAD")
        return None if courant == tour["branche"] else f"la branche courante est {courant}, pas {tour['branche']}."
    if v in ("AMÉLIORÉ", DEPART):
        return None
    tour.pop("changements_etrangers", None)
    fichiers, neufs, commits = _changements_non_annules(tour)
    if fichiers:
        return (f"tour sans branche fermé « {v} » alors que des fichiers suivis par git ont changé ({', '.join(fichiers[:8])}"
                f"{', ...' if len(fichiers) > 8 else ''}) : annuler ces changements d'abord.")
    if neufs and not _ecrit(a.changements_etrangers):
        return (f"tour sans branche fermé « {v} » alors que des fichiers que git ne suit pas sont apparus ou ont changé ({', '.join(neufs[:8])}"
                f"{', ...' if len(neufs) > 8 else ''}) : les retirer, ou écrire à quel autre travail ils appartiennent (--changements-etrangers).")
    if commits and not _ecrit(a.changements_etrangers):
        return (f"tour sans branche fermé « {v} » alors que des commits faits pendant le tour ont changé {', '.join(commits[:8])}"
                f"{', ...' if len(commits) > 8 else ''} : les annuler, ou écrire à quel autre travail ils appartiennent (--changements-etrangers).")
    if neufs or commits:
        tour["changements_etrangers"] = {"fichiers": sorted({*neufs, *commits}), "raison": a.changements_etrangers.strip()}
    return None


def _fermer_branche(tour: dict, v: str) -> None:
    """Garder (fusion) ou annuler entièrement. Git remplace le compteur des essais par celui d'une autre branche, puis le remet :
    personne n'y écrit pendant ce temps, et un échec le rend tel qu'il était."""
    from outils import essais
    with essais._verrou():
        avant = {f: f.read_bytes() for f in (essais.JOURNAL, essais.temoin()) if f.exists()}
        try:
            _git_fermer(tour, v)
        except (OSError, ValueError, SystemExit):
            for f, octets in avant.items():
                essais.remplacer(f, octets)
            raise


def _git_fermer(tour: dict, v: str) -> None:
    """La suite de `_fermer_branche` : fusion si le tour est gardé, sinon seuls les rapports et le journal reviennent."""
    _git("add", "-A")
    _git("commit", "-q", "--allow-empty", "-m", f"exp t{tour['id']:03d} (etape {tour['etape']}) : {v} - {tour['idee']}")
    _git("checkout", "-q", tour["branche_principale"])
    if v in ("AMÉLIORÉ", DEPART):
        r = subprocess.run(["git", "merge", "-q", "--no-ff", tour["branche"], "-m", f"Tour {tour['id']} gardé : {tour['idee']} ({v})"],
                           cwd=RACINE, capture_output=True, text=True)
        if r.returncode != 0:
            _git("merge", "--abort", verifier=False)
            _git("checkout", "-q", tour["branche"])
            raise ValueError(f"la fusion de {tour['branche']} a échoué, rien n'est gardé, le tour reste ouvert : {(r.stderr or r.stdout).strip()}")
        return
    for chemin in ("rapports", "docs/IDEES.md"):
        _git("checkout", tour["branche"], "--", chemin, verifier=False)
    _inscrire_tour(tour)
    for chemin in ("rapports", "docs/IDEES.md"):                      # un par un : un chemin absent ferait échouer l'ajout des deux
        _git("add", "-A", chemin, verifier=False)
    _git("commit", "-q", "--allow-empty", "-m", f"Tour {tour['id']} annulé ({v}) : {tour['idee']} - rapports conservés")


@_refus_propre
def cmd_fermer(a) -> int:
    from outils import essais

    def refuser(raison: str) -> int:
        print("REFUS : " + raison)
        return 4

    essais.exiger_rien_perdu()                       # journal des essais abîmé ou raccourci : rien ne se ferme, rien ne se perd
    tour = next((t for t in lire_journal() if t["id"] == a.id), None)
    if tour is None:
        return refuser(f"tour {a.id} inconnu.")
    if tour.get("verdict"):
        return refuser(f"tour {a.id} déjà fermé ({tour['verdict']}).")
    v = _verdict(a.verdict)
    ouverture = _ouvertures(essais.lire()).get(tour["id"])
    if v != "PANNE" and ouverture and ouverture[1] != _empreinte_ouverture(tour):
        return refuser(f"ce qui a été écrit à l'ouverture du tour {a.id} (idée, pari, reculs annoncés...) a changé au journal depuis : le remettre comme il "
                       f"était, ou fermer le tour en PANNE.")
    premier = bool(a.premier) or v == DEPART
    if premier and v not in ("AMÉLIORÉ", DEPART):
        return refuser(f"--premier déclare un champion de départ : il ne va pas avec « {v} ».")
    a_lancer = tour["etape"] in ETAPES_SANS_SCORE and v == "AMÉLIORÉ"                  # le juge que la machine va lancer écrira le rapport
    if a.rapport and not a_lancer and not (RACINE / a.rapport).exists():
        return refuser(f"rapport introuvable ({a.rapport}). Chaque chiffre vient d'un test réellement exécuté.")
    if v != "PANNE" and not a.rapport and not a_lancer:
        return refuser("un verdict autre que PANNE exige le chemin du rapport (--rapport).")
    refus = _refus_traces(a, tour, v)
    if refus:
        return refuser(refus)
    etat, infos = lire_etat(), {}
    if tour["etape"] in ETAPES_SANS_SCORE:
        if premier:
            return refuser("cette étape n'a pas de liste d'ordres : elle n'a pas de champion de départ.")
        if a_lancer:
            refus, infos["juge_lance"] = _lancer_juge(getattr(a, "juge", None), a.rapport, tour)
            if refus:
                return refuser("« AMÉLIORÉ » à une étape sans liste d'ordres : " + refus + ".")
            a.rapport = infos["juge_lance"]["rapport"] or infos["juge_lance"]["trace"]        # la copie gardée : l'original sera réécrit
    elif v == "PANNE":
        if a.candidat and (RACINE / a.candidat).is_file():             # une panne n'est pas jugée, mais sa liste est comptée
            try:
                infos = {"candidat": a.candidat, "empreinte_table": _lire_liste(RACINE / a.candidat)[1], "candidat_non_juge": True}
                essais.noter(tour["etape"], f"boucle tour {tour['id']} (panne)", 1, empreinte=infos["empreinte_table"], genre="score", tour=tour["id"])
            except ValueError as e:
                print("NOTE :", e)
    else:
        demande = v
        refus, v, infos = _juger_candidat(a, tour, etat, v, premier)
        if not refus and v in ECHECS and demande not in ECHECS:       # recul non annoncé : l'échec doit lui aussi tout annuler
            print(f"NOTE : {infos['raison_de_la_fermeture']} ; le tour se ferme « {v} ».")
            refus = _refus_traces(a, tour, v)
        if refus:
            return refuser(refus)
    # --- le tour compte au moins un essai, inscrit ici si rien ne l'a été pendant le tour
    if essais.compte(tour["etape"], tour=tour["id"])["n_essais"] < 1:
        essais.noter(tour["etape"], f"boucle tour {tour['id']} ({v}, aucun essai inscrit pendant le tour)", 1, genre="score", tour=tour["id"])
    gagnants = _gagnants_du_tour(tour, etat)
    fin = _maintenant()
    tour.update({"fin": fin, "duree_s": _duree_s(tour["debut"], fin), "verdict": v, "rapport": a.rapport,
                 **{k: infos.get(k) for k in ("score_avant", "score_apres", "score_mesure", "comparaison", "candidat", "sha256_candidat",
                                              "empreinte_table", "periode", "decision_du_juge", "raison_du_juge", "mesures_du_juge", "champion_battu",
                                              "raison_de_la_fermeture", "juge_lance")},
                 "par_departage": bool(infos.get("par_departage")), "reculs": infos.get("reculs", []),
                 "reculs_acceptes": infos.get("reculs_acceptes") if v == "AMÉLIORÉ" and infos.get("reculs") else None,
                 "sans_candidat": a.sans_candidat if v in ECHECS and not a.candidat else None,
                 "candidat_non_juge": bool(infos.get("candidat_non_juge")), "gagnants_du_juge": gagnants,
                 "progres_refuse_par_le_chercheur": bool(gagnants) and v != "AMÉLIORÉ",
                 "essais": int(essais.compte(tour["etape"], tour=tour["id"])["n_essais"]), "nb_essais_lus": essais.total_inscrit(),
                 "ignores_modifies": _ignores_modifies(tour["debut"]), "lecon": a.lecon, "idees_nees": a.idees_nees})
    if gagnants and v != "AMÉLIORÉ":
        noms = {x["empreinte"]: x.get("candidat") for x in tour.get("jugements") or []}
        print(f"NOTE : le juge a donné gagnante la liste {noms.get(gagnants[-1]) or 'd’empreinte ' + gagnants[-1][:12]}, mais le tour est fermé « {v} » : "
              f"c'est écrit dans le tour. Elle peut encore être présentée dans un autre tour.")
    garde = tour["etape"] not in ETAPES_SANS_SCORE and v in ("AMÉLIORÉ", DEPART)
    with _verrou():                                  # de la relecture à la fin de git : aucun autre tour ne s'ouvre ni ne se ferme
        tour["jugements"] = _tour_ouvert(tour["id"]).get("jugements") or []
        ancien = champion_de_depart(etat, tour["etape"])[0]
        if garde and champion_de_depart(lire_etat(), tour["etape"])[0] != ancien:
            return refuser("le champion a changé pendant le jugement (un autre tour vient d'être gardé) : refermer ce tour, le juge comparera au nouveau.")
        sauve = {f: f.read_text(encoding="utf-8") if f.exists() else None for f in (JOURNAL, ETAT)}
        repere = None
        try:
            if garde:
                tour["copie_table"] = _garder_copie(infos)
                repere = _couronner(tour, infos, ancien)
            _inscrire_tour(tour)
            if v == "AMÉLIORÉ" and garde:
                _lever_les_marques(tour)
            if tour.get("branche"):
                _fermer_branche(tour, v)
        except (OSError, ValueError, SystemExit):    # pas de tour « AMÉLIORÉ » sans champion, ni l'inverse
            for f, texte in sauve.items():
                f.unlink(missing_ok=True) if texte is None else _remplacer(f, texte)
            if repere:                               # les essais inscrits au même moment par un autre programme restent
                essais.retirer_couronnement(repere)
            raise
    if tour["ignores_modifies"]:
        print(f"NOTE : {len(tour['ignores_modifies'])} fichier(s) ignoré(s) par git ont changé pendant le tour, git ne peut pas les remettre en état : "
              + ", ".join(tour["ignores_modifies"][:8]))
    suite = f", score officiel {tour['score_avant']} → {tour['score_apres']} pb/j" if garde and v != DEPART else \
        f", score officiel de départ {tour['score_apres']} pb/j" if garde else ""
    print(f"TOUR {tour['id']} FERMÉ : {v} (durée {tour['duree_s']} s, essais comptés pendant le tour : {tour['essais']}{suite})")
    return 0


def resume(etape: int | None = None) -> dict:
    tours = lire_journal()
    clos = _clos(tours, etape)
    par_verdict = {v: sum(1 for t in clos if t["verdict"] == v) for v in VERDICTS}
    interdites = []
    for t in clos:                                   # une approche par groupe de noms quasi identiques
        memes = [x for x in clos if x["etape"] == t["etape"] and meme_nom(x["approche"], t["approche"])]
        if memes[0] is t and (sum(x["verdict"] in ECHECS for x in memes) >= MAX_ECHECS_IDENTIQUES
                              or sum(x["verdict"] == "PANNE" for x in memes) >= MAX_PANNES_IDENTIQUES):
            interdites.append(f"e{t['etape']}:{_norme(t['approche'])}")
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
        "approches_interdites": sorted(interdites), "tours_depuis_dernier_progres": sans_progres,
        "familles_des_derniers_tours": [t["famille"] for t in derniers],
        "dernier_progres": next((t["id"] for t in reversed(utiles) if t["verdict"] == "AMÉLIORÉ"), None),
        "progres_refuses": [t["id"] for t in clos if t.get("progres_refuse_par_le_chercheur")],
        "champions": lire_etat()["champions"],
    }


def _regards_distincts(regards: list[dict], tours: list[dict]) -> int:
    """Regards sur la zone de contrôle. Le registre garde une ligne par relecture ; quand la machine à boucles rejuge la même
    liste dans le même tour (fermeture refusée puis reprise, un autre jour peut-être), rien de neuf n'est appris : un seul
    regard. Celui dont le motif imite celui de la boucle compte : le tour cité doit exister au journal, à cette étape, et avoir
    jugé cette liste. Les regards des juges de mérite au nom d'un champion comptent ensemble (`scelle.compter_regards`), à une
    condition : son empreinte, entière, est celle d'une liste que la boucle avait DÉJÀ jugée à cette étape au moment du regard.
    Sinon, chacun compte, pour toujours : juger la liste ensuite ne fait pas baisser le compte."""
    from outils import scelle
    juges = {(t["etape"], str(t["id"]), x["empreinte"][:12]) for t in tours for x in t.get("jugements") or []}
    connues: dict = {}                               # (étape, empreinte) : heure du premier jugement de cette liste
    for cle, quand in [((t["etape"], sha), x["quand"]) for t in tours for x in t.get("jugements") or [] for sha in (x["empreinte"], x.get("sha256"))] \
            + [((t["etape"], t.get("sha256_candidat")), t["fin"]) for t in tours if isinstance(t.get("fin"), str) and not t.get("candidat_non_juge")]:
        connues[cle] = min(quand, connues.get(cle, quand))

    def champion_de(r: dict) -> str | None:
        nom, sha = str(r.get("motif") or ""), r.get("empreinte")
        if not isinstance(sha, str) or not nom.startswith(f"champion {sha[:12]} : ") or (r.get("etape"), sha) not in connues:
            return None
        return sha[:12] if str(r.get("quand") or "") >= connues[r.get("etape"), sha] else None

    vus, autres = set(), []
    for r in regards:
        x = MOTIF_DE_LA_BOUCLE.match(str(r.get("motif") or ""))
        if x and r.get("empreinte") is None and (r.get("etape"), *x.groups()) in juges:
            vus.add((r.get("etape"), *x.groups()))
        else:
            autres.append(r)
    return len(vus) + scelle.compter_regards(autres, champion_de)


def compte_essais() -> dict:
    """Nombre total d'essais (toutes étapes), variance des Sharpe journaliers enregistrés et nombre de journées des
    essais : entrées du Deflated Sharpe. Tout vient du compteur automatique (outils/essais.py) ; chaque regard sur
    la zone de contrôle compte pour un essai de plus (`_regards_distincts`)."""
    from outils import essais, scelle
    c = essais.compte()
    tours = lire_journal()
    regards = _regards_distincts(scelle.lire_registre().get("regards_controle", []), tours)
    return {"n_essais": int(c["n_essais"] + regards), "n_tours": len(_clos(tours)), "regards_controle": regards,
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
    o.add_argument("--changement", default=None, help="ce qui a changé d'important (au moins 20 caractères) si l'approche a déjà échoué")
    o.add_argument("--reculs-acceptes", default=None, help="pourquoi le recul des mesures annoncées est le prix voulu de l'idée : s'écrit avant le test, jamais après")
    o.add_argument("--mesures-en-recul", nargs="+", default=None, choices=MESURES_SUIVIES, help=f"mesures qui ont le droit de reculer ({RECULS_MAX} au plus)")
    o.add_argument("--indice", default=None, help="indice des listes d'ordres du tour (NAS100, USTEC, HK50...) : elles sont notées avec le levier de cet indice")
    o.add_argument("--sans-branche", default=None, help="raison pour laquelle ce tour n'a pas de branche git (ex. mesure sans changement de code)")
    f = sp.add_parser("fermer")
    f.add_argument("--id", type=int, required=True)
    f.add_argument("--verdict", required=True)
    f.add_argument("--rapport", default=None)
    f.add_argument("--candidat", default=None, help="liste d'ordres du candidat (.parquet ou .csv) : les juges sont relancés dessus")
    f.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=None, help="période jugée (fin exclue)")
    f.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    f.add_argument("--lecon", required=True)
    f.add_argument("--juge", default=None, help="étapes 1, 9, 10, 11 : juge figé que la machine lance, avec ses arguments (ex. \"outils/porte.py 9\")")
    f.add_argument("--sans-candidat", default=None, help="raison pour laquelle un échec n'a pas de liste d'ordres (étapes 2 à 8)")
    f.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    f.add_argument("--changements-etrangers", default=None, help="à quel autre travail appartiennent les commits et les fichiers neufs apparus pendant un tour sans branche")
    f.add_argument("--idees-nees", default=None)
    f.add_argument("--premier", action="store_true", help="champion de départ de l'étape : première liste (étape 2) ou champion de l'étape précédente")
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
