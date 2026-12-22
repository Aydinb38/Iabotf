"""Relit le catalogue des idees de l'etape 3 et rend 0 seulement s'il est entier et coherent.

    python3 labo/experiences/catalogue/verifier.py [catalogue.json [IDEES.md [complement.md]]]

Controle : chaque fiche du complement (section 3) est rangee ; fiches et hypotheses se citent dans les deux sens ; les noms de variables
existent dans la table du socle ; listes fermees ; identifiants uniques ; chaque hypothese a sa ligne dans docs/IDEES.md et chaque ligne
venue du catalogue a son hypothese ; IDEES.md dit la meme chose que le catalogue (ecrire_idees.py n'y changerait rien ; titre, etape, gain
et cout des lignes existantes) ; gain et cout suivent les regles de rangement.

Format 2 : la cle « retirees » nomme les fiches et les hypotheses retirees par une decision (source non permise). Un identifiant retire ne
revient nulle part : ni hypothese, ni ligne d'IDEES.md, ni texte du catalogue ; la fiche retiree est vide et marquee ici et dans le
complement. La liste exacte des retraits et le nombre de variables sont ecrits dans ce script : en oter un du catalogue se voit. Les echecs
et les sources retires gardent dans le complement la marque de leur decision (D134 ou D136). Affiche ensuite les comptes. Aucune donnee de
marche n'est lue.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RACINE))

CATALOGUE = RACINE / "docs/recherche/catalogue_etape3.json"
IDEES = RACINE / "docs/IDEES.md"
COMPLEMENT = RACINE / "docs/recherche/sources/complement_etape3.md"
MARQUE = "catalogue_etape3.json"      # dans la cellule « Origine » : ligne ecrite par ecrire_idees.py
COLONNES = 9

FAMILLES_FICHE_3 = [
    "ouvertures et fermetures de séance", "zone de bruit", "retour au VWAP", "repli dans la tendance", "cassure après compression",
    "faux départ et prise de liquidité", "niveaux de la veille, de la nuit et de la séance précédente", "gaps", "excès puis retour",
    "avance ou retard face aux autres indices", "vitesse et déséquilibre des ticks", "saisonnalité par heure et par jour", "régimes de marché"]
FAMILLES = FAMILLES_FICHE_3 + [
    "calendrier et annonces", "flux, enchères et options", "nouvelles et chocs", "modèle appris et étiquettes", "sorties et gestion",
    "garde-fou", "témoin négatif"]
TRANCHES = ["nuit américaine", "Asie", "ouverture et matin de l'Europe", "midi européen", "ouverture et matin des États-Unis",
            "après-midi des États-Unis", "clôture", "après clôture", "toutes les heures"]
SENS = ["achat", "vente", "les deux", "aucun"]
FREQUENCES = ["plusieurs par jour", "une par jour", "rare"]
PREUVES = ["net de frais hors échantillon", "net de frais", "brut", "sans chiffre", "échec annoncé"]
ETAPES = ["3", "4", "5", "6", "7"]
GAINS = ["élevé", "moyen", "faible"]                 # ordre de docs/IDEES.md : le meilleur gain d'abord
COUTS = ["faible", "moyen", "élevé"]                 # puis le moins cher
DONNEES = ["ticks de l'indice", "second indice", "calendrier daté"]      # ou « absente : ... »
INDICES = ["tous", "NAS100", "US500", "US30", "GER40", "UK100", "FRA40", "EUSTX50", "AUS200", "JP225", "HK50", "NETH25", "E35", "CHINAH"]
SANS_TICKS = ["CA60"]                                # indice d'une fiche, mais pas d'une hypothese

DECISION = "D134"
MARQUE_RETRAIT = f"fiche retirée ({DECISION})"          # titre de la fiche, ici et dans le complement
RAISON_RETRAIT = f"retirée : source non permise ({DECISION})"

# Ce qui a ete retire, ecrit ici une fois pour toutes : un retrait efface du catalogue ou un ancien texte revenu (reunion de branches) est
# une faute. Un nouveau retrait s'ajoute ici et dans la cle « retirees ».
FICHES_RETIREES = {f"N{n:03d}" for n in (11, 12, 13, 14, 16, 17, 18, 21, 22, 23, 24, 25, 26, 27, 29, 50, 108, 121, 233)}
HYPOTHESES_RETIREES = {
    "OUV-8", "OUV-16", "GAP-4", "EXT-20", "EXT-22", "AVR-5", "AVR-7", "AVR-8", "AVR-9", "AVR-10", "AVR-11", "AVR-12", "NEG-12", "ANN-5",
    "ANN-6", "ANN-7", "ANN-8", "ANN-9", "ANN-10", "ANN-25", "ANN-26", "REG-14"}
# {numero ou identifiant: decision ecrite dans sa marque}. D136 : pages ouvertes par un lecteur tiers apres un message de limite ; aucune fiche.
ECHECS_RETIRES = {n: DECISION for n in (34, 35, 41, *range(392, 398), 455, 456, 457, 1167)} | {
    n: "D136" for n in (795, *range(823, 827), 829)}
SOURCES_RETIREES = {f"{prefixe}-{n}": DECISION for prefixe, numeros in {
    "FABRICATION_PRIX-T16": [13], "OUVERTURES-T3": [*range(1, 13), 31], "OUVERTURES-T5": range(3, 16), "OUVERTURES-T6": [38],
    "OUVERTURES-T17": [10], "PRATIQUE-T3": [3], "PRATIQUE-T5": [*range(1, 15), 18, 22], "VWAP_EXCES-T3": [1, *range(3, 9), 15],
    "SAISONNALITE_REGIMES-T6": range(1, 6), "SAISONNALITE_REGIMES-T8": [1], "SAISONNALITE_REGIMES-T10": range(1, 5)}.items() for n in numeros} | {
    f"{prefixe}-{n}": "D136" for prefixe, numeros in {
        "HEURES_CREUSES-T5": [*range(1, 6), *range(7, 14)], "REFUTATIONS-T6": ["A", 32]}.items() for n in numeros}
NOTES_RETIREES = {DECISION: 13, "D136": 3}             # notes de la section 6 qui ne sont plus que « - Tour n : retiré (…). »
SITE_REFUSE = "sywbdt.substack.com"                   # son robots.txt refuse les robots : aucune ligne de source sans la marque
NOMBRE_VARIABLES = 638                                # a changer ici quand une variable entre au catalogue ou en sort
LIGNE_RETRAIT = f"Lignes retirées ({DECISION}) : "      # sous le tableau d'IDEES.md, ecrite par ecrire_idees.py

CHAMPS_FICHE = {"titre", "bloc", "famille", "sens", "tranches", "indices", "occasions_par_jour", "frequence", "preuve", "donnees",
                "testable", "raison_non_testable", "hypotheses"}
CHAMPS_HYPOTHESE = {"id", "ligne_existante", "etape", "famille", "titre", "regle", "sens", "tranches", "indices", "fiches",
                    "variables_socle", "primitives_a_ecrire", "donnees", "frequence", "gain_attendu", "raison_gain", "cout", "raison_cout"}
CHAMPS_VARIABLE = {"nom", "definition", "dans_la_table", "primitive_existante", "fiches"}


def fiches_du_complement(texte: str) -> list[str]:
    """Les fiches de la section 3 : un titre « #### N » suivi de trois chiffres."""
    m = re.search(r"^## 3\).*?(?=^## 4\)|\Z)", texte, re.M | re.S)
    return re.findall(r"^#### (N\d{3})\b", m.group(0), re.M) if m else []


def textes_du_complement(texte: str) -> dict[str, tuple[str, list[str]]]:
    """{fiche: (suite de sa ligne de titre, lignes non vides de son texte)}, section 3 seulement."""
    m = re.search(r"^## 3\).*?(?=^## 4\)|\Z)", texte, re.M | re.S)
    s = {}
    for bloc in re.split(r"^(?=#{3,4} )", m.group(0), flags=re.M) if m else []:
        t = re.match(r"#### (N\d{3})\b *(.*)\n?", bloc)
        if t:
            s[t[1]] = (t[2].strip(), [l for l in bloc[t.end():].splitlines() if l.strip() and l.strip() != "---"])
    return s


def comptes_du_complement(texte: str) -> list[str]:
    """Notes retirees (section 6), et comptes que le complement ecrit en toutes lettres : ils doivent etre ceux du fichier."""
    fautes = []
    m = re.search(r"^### Sources non lues.*?(?=^## 7\))", texte, re.M | re.S)
    notes = re.findall(r"^- Tour \d+ : (.*)$", m.group(0), re.M) if m else []
    for decision, n in NOTES_RETIREES.items():
        vues = sum(x == f"retiré ({decision})." for x in notes)
        if vues != n:
            fautes.append(f"notes retirees : {vues} marques « retiré ({decision}) » en section 6, {n} attendues")

    m = re.search(r"^### Liste complète des échecs.*?(?=^## 5\))", texte, re.M | re.S)
    echecs = [int(n) for n in re.findall(r"^(\d+)\. ", m.group(0), re.M)] if m else []

    def par(valeurs):
        c = Counter(valeurs)
        return f"{c[DECISION]} par {DECISION}, {c['D136']} par D136"

    retirees, lectures, debut = sum(NOTES_RETIREES.values()), len(SOURCES_RETIREES), [n for n in echecs if n <= 940]
    lignes = sum(l.startswith("| ") and "retirée (D13" in l.split("|")[-2] for l in texte.splitlines())
    ote = [d for n, d in ECHECS_RETIRES.items() if n <= 940]
    for attendu in (
            f"{len(ECHECS_RETIRES)} sont retirés, il en reste {f'{len(echecs) - len(ECHECS_RETIRES):,}'.replace(',', ' ')}.",
            f"{len(debut) - len(ote)} constats pour les tours 1 à 6 : {len(debut)} numéros, dont {len(ote)} retirés ({par(ote)}).",
            f"{len(notes) - retirees} notes des chercheurs,",
            f"({len(notes)} avec les {retirees} notes retirées : {par(Counter(NOTES_RETIREES).elements())})",
            f"{lectures} d'entre elles ({lignes} lignes) sont retirées et ne servent plus ({par(SOURCES_RETIREES.values())}).",
            f"{lectures} des lectures notées ne servent plus : {par(SOURCES_RETIREES.values())}."):
        if attendu not in texte:
            fautes.append(f"compte ecrit dans le complement : « {attendu} » attendu, absent")
    return fautes


def retraits_du_complement(texte: str) -> list[str]:
    """Les fautes de la table des sources (section 1) et des echecs (section 4) : la marque du retrait doit y etre, et le texte non."""
    fautes, vues, echecs = [], set(), {}
    source = re.compile(r"[A-Z][A-Z_]+-T\d+-(?:[A-Z]*\d+|[A-Z]\b)")
    for l in texte.splitlines():
        if l.startswith("| ") and source.match(l[2:]):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            ids = set(c[0].split(" ; "))
            retirees = ids & SOURCES_RETIREES.keys()
            vues |= retirees
            if ids == retirees and c[-1] not in {f"retirée ({SOURCES_RETIREES[i]})" for i in ids}:
                fautes.append(f"source {c[0]} : retiree, mais sans la seule marque « retirée ({SOURCES_RETIREES[min(ids)]}) »")
            for i in sorted(retirees) if ids != retirees else []:    # ligne melee : la marque nomme la lecture retiree
                if f"retirée ({SOURCES_RETIREES[i]}) pour {i}" not in c[-1].split(" // "):
                    fautes.append(f"source {i} : retiree, sans sa marque dans une ligne qui garde d'autres lectures")
            if retirees and ids != retirees and len(c[-1].split(" // ")) != len(ids):
                fautes.append(f"source {c[0]} : {len(ids)} lectures, une partie de texte pour chacune attendue")
            if SITE_REFUSE in l and not retirees:
                fautes.append(f"source {c[0]} : site qui refuse les robots, absente des sources retirees")
        elif l.startswith("- **Sources** :"):
            for i in sorted(set(source.findall(l)) & SOURCES_RETIREES.keys()):
                fautes.append(f"source {i} : retiree, citee par une fiche en place")
        elif m := re.match(r"(\d+)\. (.*?)(?: \[([^\[\]]*)\])?$", l):
            if m[3] and source.match(m[3]):
                n, sources = int(m[1]), set(m[3].split(" ; "))
                echecs[n] = m[2]
                if n not in ECHECS_RETIRES and sources & SOURCES_RETIREES.keys():
                    fautes.append(f"echec {n} : cite une source retiree ({', '.join(sorted(sources & SOURCES_RETIREES.keys()))})")
    for i in sorted(SOURCES_RETIREES.keys() - vues):
        fautes.append(f"source {i} : retiree, absente de la table des sources (l'adresse doit rester)")
    for n, decision in sorted(ECHECS_RETIRES.items()):
        if echecs.get(n) != f"retiré ({decision})":
            fautes.append(f"echec {n} : retire, mais son texte n'est pas la seule marque « retiré ({decision}) »")
    return fautes + comptes_du_complement(texte)


def ligne_retrait(cat: dict) -> str:
    return LIGNE_RETRAIT + ", ".join(cat["retirees"]["hypotheses"]) + "."


def cellules(ligne: str) -> list[str] | None:
    """Les cellules d'une ligne du tableau des idees ; None pour toute autre ligne (titre, separateur, texte)."""
    ligne = ligne.strip()
    c = [x.strip() for x in ligne[1:-1].split("|")] if ligne.startswith("|") and ligne.endswith("|") else []
    return c if c and re.fullmatch(r"[A-Z0-9]+-\d+", c[0]) else None


def lignes_idees(texte: str) -> dict[str, list[str]]:
    """{identifiant: cellules} ; un identifiant ecrit deux fois est une faute, signalee par verifier()."""
    return {c[0]: c for c in map(cellules, texte.splitlines()) if c}


def verifier(cat: dict, idees: str, complement: str) -> list[str]:
    from labo.portable.variables import PAR_NOM

    fautes: list[str] = []
    faute = fautes.append

    def dans(ou, champ, valeur, liste):
        if valeur not in liste:
            faute(f"{ou} : {champ} hors liste ({valeur!r})")

    def liste_de(ou, champ, valeurs, liste):
        if not isinstance(valeurs, list) or not valeurs:
            faute(f"{ou} : {champ} vide")
            return
        for v in valeurs:
            dans(ou, champ, v, liste)

    def donnees(ou, valeurs):
        liste_de(ou, "donnees", [v for v in valeurs if not str(v).startswith("absente : ")] or DONNEES, DONNEES)

    def champs(ou, objet, attendus):
        if set(objet) != attendus:
            faute(f"{ou} : champs manquants {sorted(attendus - set(objet))}, en trop {sorted(set(objet) - attendus)}")
            return False
        return True

    if cat.get("format") != 2:
        faute("format inconnu")
    fiches, hypotheses, variables = cat.get("fiches", {}), cat.get("hypotheses", []), cat.get("variables", [])
    retirees = cat.get("retirees")
    if not isinstance(retirees, dict) or set(retirees) != {"decision", "fiches", "hypotheses"} or retirees["decision"] != DECISION:
        faute(f"cle « retirees » absente ou mal formee (decision {DECISION}, fiches, hypotheses)")
        retirees = {"decision": DECISION, "fiches": [], "hypotheses": []}
    f_ret, h_ret = set(retirees["fiches"]), set(retirees["hypotheses"])
    for champ in ("fiches", "hypotheses"):
        for i, n in Counter(retirees[champ]).items():
            if n > 1:
                faute(f"{i} : nomme {n} fois dans retirees")
    for quoi, attendu, ecrit in (("fiche", FICHES_RETIREES, f_ret), ("hypothese", HYPOTHESES_RETIREES, h_ret)):
        for i in sorted(attendu - ecrit):
            faute(f"{i} : {quoi} retiree, absente de la cle « retirees »")
        for i in sorted(ecrit - attendu):
            faute(f"{i} : {quoi} dite retiree, absente de la liste fixe de verifier.py")
    fautes += retraits_du_complement(complement)
    interdits = re.compile(r"\b(" + "|".join(map(re.escape, sorted(f_ret | h_ret))) + r")\b") if f_ret | h_ret else re.compile(r"(?!)")

    def sans_retiree(ou, objet):
        for i in sorted(set(interdites_dans(objet)) - {ou}):
            faute(f"{ou} : cite {i}, qui est retiree")

    def interdites_dans(objet):
        return interdits.findall(json.dumps(objet, ensure_ascii=False))

    # --- fiches du complement
    attendues = fiches_du_complement(complement)
    if not attendues:
        faute("aucune fiche trouvee dans la section 3 du complement")
    for n in attendues:
        if n not in fiches:
            faute(f"{n} : fiche du complement absente du catalogue")
    for n in fiches:
        if n not in attendues:
            faute(f"{n} : fiche du catalogue absente du complement")

    # --- fiches retirees
    marquees = {n for n, (titre, _) in textes_du_complement(complement).items() if "retirée" in titre}
    for n in sorted(f_ret | marquees | {n for n, f in fiches.items() if "retiree" in f}):
        titre, texte = textes_du_complement(complement).get(n, ("", []))
        if n not in f_ret:
            faute(f"{n} : fiche marquee retiree, absente de la cle « retirees »")
        if titre != f"— {MARQUE_RETRAIT}":
            faute(f"{n} : fiche retiree sans la marque « {MARQUE_RETRAIT} » dans le complement")
        elif len(texte) != 1 or not texte[0].startswith("Retirée : "):
            faute(f"{n} : fiche retiree qui garde du texte dans le complement (une seule ligne « Retirée : … » permise)")
        f = fiches.get(n)
        if f is None:
            faute(f"{n} : fiche retiree absente du catalogue")
        elif f.get("retiree") is not True or f.get("titre") != MARQUE_RETRAIT or f.get("raison_non_testable") != RAISON_RETRAIT:
            faute(f"{n} : identifiant retire reutilise, ou fiche retiree mal marquee dans le catalogue")

    # --- hypotheses
    ids = Counter(h.get("id") for h in hypotheses)
    for i, n in ids.items():
        if n > 1:
            faute(f"{i} : identifiant ecrit {n} fois")
    cite = {}                                         # identifiant -> fiches citees
    for h in hypotheses:
        ou = str(h.get("id"))
        if not champs(ou, h, CHAMPS_HYPOTHESE):
            continue
        cite.setdefault(h["id"], set()).update(h["fiches"])
        if ou in h_ret:
            faute(f"{ou} : identifiant retire, present dans les hypotheses")
        sans_retiree(ou, h)
        if not re.fullmatch(r"[A-Z][A-Z0-9]*-\d+", ou):
            faute(f"{ou} : identifiant mal forme")
        for champ in ("titre", "regle", "raison_gain", "raison_cout"):
            if not str(h[champ]).strip():
                faute(f"{ou} : {champ} vide")
        dans(ou, "etape", h["etape"], ETAPES)
        dans(ou, "famille", h["famille"], FAMILLES)
        dans(ou, "sens", h["sens"], SENS)
        dans(ou, "frequence", h["frequence"], FREQUENCES)
        dans(ou, "gain_attendu", h["gain_attendu"], GAINS)
        dans(ou, "cout", h["cout"], COUTS)
        liste_de(ou, "tranches", h["tranches"], TRANCHES)
        liste_de(ou, "indices", h["indices"], INDICES)
        donnees(ou, h["donnees"])
        if not h["fiches"]:
            faute(f"{ou} : aucune fiche citee")
        for n in h["fiches"]:
            if n not in fiches:
                faute(f"{ou} : fiche inconnue {n}")
            elif ou not in fiches[n].get("hypotheses", []):
                faute(f"{ou} : cite {n}, qui ne la cite pas en retour")
        for v in h["variables_socle"]:
            if v not in PAR_NOM:
                faute(f"{ou} : variable inconnue de la table du socle ({v})")
        # regles de rangement (docs/recherche/SYNTHESE.md, section 2, complement de l'etape 3)
        if h["gain_attendu"] == "élevé" and h["frequence"] != "plusieurs par jour":
            faute(f"{ou} : gain « élevé » sans plusieurs occasions par jour")
        if h["gain_attendu"] != "faible" and h["frequence"] == "rare":
            faute(f"{ou} : gain « {h['gain_attendu']} » pour une occasion rare")
        if h["gain_attendu"] != "faible" and h["fiches"] and all(fiches.get(n, {}).get("preuve") == "sans chiffre" for n in h["fiches"]):
            faute(f"{ou} : gain « {h['gain_attendu']} » sans aucun chiffre dans les fiches")
        if h["cout"] == "faible" and h["primitives_a_ecrire"]:
            faute(f"{ou} : cout « faible » avec une primitive a ecrire")

    # --- fiches
    for n, f in fiches.items():
        if n in f_ret or "retiree" in f:
            if not champs(n, f, CHAMPS_FICHE | {"retiree"}):
                continue
            dans(n, "bloc", f["bloc"], list("ABCDEF"))
            dans(n, "famille", f["famille"], FAMILLES)
            if f["testable"] is not False:
                faute(f"{n} : fiche retiree dite testable")
            for champ in ("hypotheses", "sens", "tranches", "indices", "occasions_par_jour", "frequence", "preuve", "donnees"):
                if f[champ]:
                    faute(f"{n} : fiche retiree avec un champ rempli ({champ})")
            continue
        if not champs(n, f, CHAMPS_FICHE):
            continue
        sans_retiree(n, f)
        dans(n, "bloc", f["bloc"], list("ABCDEF"))
        dans(n, "famille", f["famille"], FAMILLES)
        dans(n, "sens", f["sens"], SENS)
        dans(n, "frequence", f["frequence"], FREQUENCES)
        dans(n, "preuve", f["preuve"], PREUVES)
        liste_de(n, "tranches", f["tranches"], TRANCHES)
        liste_de(n, "indices", f["indices"], INDICES + SANS_TICKS)
        donnees(n, f["donnees"])
        if f["testable"] is True:
            if not f["hypotheses"]:
                faute(f"{n} : fiche testable sans hypothese")
        elif f["testable"] is False:
            if f["hypotheses"]:
                faute(f"{n} : fiche non testable avec une hypothese")
            if not f["raison_non_testable"].strip():
                faute(f"{n} : fiche non testable sans raison")
        else:
            faute(f"{n} : testable doit etre vrai ou faux")
        for i in f["hypotheses"]:
            if n not in cite.get(i, ()):
                faute(f"{n} : cite {i}, qui ne la cite pas en retour ou n'existe pas")

    # --- variables
    if len(variables) != NOMBRE_VARIABLES:
        faute(f"{len(variables)} variables au catalogue, {NOMBRE_VARIABLES} attendues (NOMBRE_VARIABLES dans verifier.py)")
    for nom, n in Counter(v.get("nom") for v in variables).items():
        if n > 1:
            faute(f"variable {nom} : nom ecrit {n} fois")
    for v in variables:
        ou = f"variable {v.get('nom')}"
        if not champs(ou, v, CHAMPS_VARIABLE):
            continue
        sans_retiree(ou, v)
        if not v["fiches"]:
            faute(f"{ou} : aucune fiche")
        if v["dans_la_table"] is not None and v["dans_la_table"] not in PAR_NOM:
            faute(f"{ou} : inconnue de la table du socle ({v['dans_la_table']})")
        for n in v["fiches"]:
            if n not in fiches:
                faute(f"{ou} : fiche inconnue {n}")

    # --- docs/IDEES.md
    lignes = [c for c in map(cellules, idees.splitlines()) if c]
    for i, n in Counter(c[0] for c in lignes).items():
        if n > 1:
            faute(f"{i} : {n} lignes dans IDEES.md")
    for c in lignes:
        if c[0] in h_ret:
            faute(f"{c[0]} : identifiant retire, present dans une ligne d'IDEES.md")
        sans_retiree(c[0], c)
    if [l for l in idees.splitlines() if l.startswith(LIGNE_RETRAIT)] != ([ligne_retrait({"retirees": retirees})] if h_ret else []):
        faute("IDEES.md : la ligne « Lignes retirées » ne dit pas la meme chose que le catalogue")
    par_id = {c[0]: c for c in lignes}
    for h in hypotheses:
        c = par_id.get(h.get("id"))
        if c is None:
            faute(f"{h.get('id')} : hypothese sans ligne dans IDEES.md")
            continue
        if len(c) != COLONNES:
            faute(f"{c[0]} : {len(c)} cellules dans IDEES.md au lieu de {COLONNES}")
            continue
        if bool(h.get("ligne_existante")) == (MARQUE in c[4]):
            faute(f"{c[0]} : « ligne_existante » ne correspond pas a IDEES.md")
        for n in h.get("fiches", []):
            if n not in re.findall(r"\bN\d{3}\b", c[4]):
                faute(f"{c[0]} : {n} absente de la cellule « Origine »")
        if h.get("ligne_existante"):                  # ecrire_idees.py ne touche pas ces cellules : c'est au catalogue de les suivre
            for nom, champ, k in (("etape", "etape", 1), ("titre", "titre", 3), ("gain", "gain_attendu", 5), ("cout", "cout", 6)):
                if c[k] != " ".join(str(h.get(champ)).replace("|", "/").split()):
                    faute(f"{c[0]} : {nom} different entre le catalogue et la ligne existante d'IDEES.md")
    for c in lignes:
        if c[0] not in ids and len(c) > 4 and MARQUE in c[4]:
            faute(f"{c[0]} : ligne d'IDEES.md venue du catalogue sans hypothese")
    if not fautes:                                    # le script d'ecriture suppose un catalogue sain
        from labo.experiences.catalogue.ecrire_idees import ecrire
        try:
            attendu = ecrire(cat, idees)[0]
        except ValueError as e:
            faute(f"IDEES.md : {e}")
        else:
            a, b = lignes_idees(idees), lignes_idees(attendu)
            for i in sorted(a.keys() | b.keys()):
                if a.get(i) != b.get(i):
                    faute(f"{i} : ligne d'IDEES.md differente du catalogue (relancer ecrire_idees.py)")
            # seulement les lignes du catalogue : une idee ajoutee a la main reste ou elle est
            if [i for i, c in a.items() if MARQUE in c[4]] != [i for i, c in b.items() if MARQUE in c[4]]:
                faute("IDEES.md : lignes du catalogue dans le mauvais ordre (relancer ecrire_idees.py)")
    return fautes


def comptes(cat: dict) -> str:
    fiches, hyp = cat["fiches"], cat["hypotheses"]
    ret = cat["retirees"]
    s = [f"fiches : {len(fiches)}, dont retirees {len(ret['fiches'])} ({ret['decision']}), testables {sum(f['testable'] for f in fiches.values())} ; "
         f"hypotheses retirees : {len(ret['hypotheses'])}",
         f"hypotheses : {len(hyp)}, dont lignes existantes {sum(h['ligne_existante'] for h in hyp)} ; "
         f"variables : {len(cat['variables'])}, dont dans la table "
         f"{sum(v['dans_la_table'] is not None for v in cat['variables'])}, avec une primitive existante seulement "
         f"{sum(v['dans_la_table'] is None and v['primitive_existante'] for v in cat['variables'])}"]

    par = " et ".join(f"{sum(x == d for x in ECHECS_RETIRES.values())} echecs, {sum(x == d for x in SOURCES_RETIREES.values())} sources ({d})"
                      for d in sorted(set(ECHECS_RETIRES.values())))
    s.append(f"retires du complement : {par}")

    def bloc(titre, compte, ordre):
        s.append(f"\n{titre}")
        s.extend(f"  {compte[x]:4d}  {x}" for x in ordre)

    bloc("hypotheses par etape", Counter(h["etape"] for h in hyp), ETAPES)
    bloc("hypotheses par famille", Counter(h["famille"] for h in hyp), FAMILLES)
    bloc("hypotheses par tranche (une hypothese peut en couvrir plusieurs)", Counter(t for h in hyp for t in h["tranches"]), TRANCHES)
    bloc("dont plusieurs occasions par jour",
         Counter(t for h in hyp if h["frequence"] == FREQUENCES[0] for t in h["tranches"]), TRANCHES)
    bloc("hypotheses par gain attendu", Counter(h["gain_attendu"] for h in hyp), GAINS)
    bloc("hypotheses par cout", Counter(h["cout"] for h in hyp), COUTS)
    croise = Counter((h["gain_attendu"], h["cout"]) for h in hyp)
    s.append("\ngain attendu et cout (faible / moyen / élevé)")
    s.extend(f"  {g:7s} " + " / ".join(str(croise[g, c]) for c in COUTS) for g in GAINS)
    raisons = Counter(f["raison_non_testable"].split(" : ")[0] for f in fiches.values() if not f["testable"])
    bloc("fiches non testables par raison", raisons, [r for r, _ in raisons.most_common()])
    vides = [x for x in FAMILLES_FICHE_3 if not any(h["famille"] == x for h in hyp)]
    s.append("\nfamilles de la fiche 3 sans hypothese testable : " + (", ".join(vides) or "aucune"))
    return "\n".join(s)


def principal(arguments: list[str]) -> int:
    chemins = [Path(a) for a in arguments] + [CATALOGUE, IDEES, COMPLEMENT][len(arguments):]
    cat = json.loads(chemins[0].read_text(encoding="utf-8"))
    fautes = verifier(cat, chemins[1].read_text(encoding="utf-8"), chemins[2].read_text(encoding="utf-8"))
    for f in fautes:
        print("FAUTE", f)
    if fautes:
        print(f"{len(fautes)} faute(s)")
        return 1
    print(comptes(cat))
    print("\ncatalogue entier et coherent")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
