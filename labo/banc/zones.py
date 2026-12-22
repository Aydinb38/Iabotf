"""Garde-fou du banc : seules les données de la zone de recherche sont lues, et une demande fautive est refusée AVANT
d'arriver au gardien (outils/scelle.py), donc sans lire un octet ni laisser une ligne au registre du scellé.

Le gardien reste le vrai juge des zones ; ce contrôle ne le remplace pas, il évite au banc de lui poser une question dont
la réponse est toujours non. Le banc ne déclare jamais de regard sur la zone de contrôle : c'est le travail des portes.
"""
from __future__ import annotations

import datetime as _dt

from labo import marche
from outils import scelle

MOIS_MAX = 3                    # au plus trois mois d'un indice chargés d'un bloc (mémoire de la machine partagée)


class HorsZoneDeRecherche(PermissionError):
    """Période demandée par le banc qui dépasse la zone de recherche."""


def fin_recherche() -> _dt.date:
    """Première date qui n'appartient plus à la zone de recherche (elle est exclue)."""
    return min(scelle.date_debut("controle"), scelle.date_debut("scelle"))


def exiger_recherche(debut: str, fin: str) -> tuple[str, str]:
    """Période [debut, fin) en dates ISO « AAAA-MM-JJ » (fin exclue) ; refuse tout ce qui dépasse la zone de recherche."""
    d, f = _dt.date.fromisoformat(debut), _dt.date.fromisoformat(fin)
    if f <= d:
        raise ValueError(f"période vide ou à l'envers : {debut} → {fin}")
    if f > fin_recherche():
        raise HorsZoneDeRecherche(f"le banc ne lit que la zone de recherche, qui finit le {fin_recherche()} (exclu) : {debut} → {fin} refusé")
    return debut, fin


def exiger_mois(debut: str, fin: str) -> tuple[str, str]:
    """Même contrôle pour des mois « AAAA-MM », le dernier compris."""
    y, m = (int(x) for x in fin.split("-")[:2])
    exiger_recherche(f"{debut[:7]}-01", _dt.date(y + m // 12, m % 12 + 1, 1).isoformat())
    return debut, fin


def charger_marche(sym: str, debut: str, fin: str, motif: str, mois_absents: str = "erreur") -> dict:
    """labo.marche.charger, après le contrôle, sans regard possible sur la zone de contrôle."""
    exiger_recherche(debut, fin)
    return marche.charger(sym, debut, fin, motif=motif, mois_absents=mois_absents)
