"""JUGE — le verdict de l'épreuve finale (étape 10). Il vient du calcul, pas de moi.

Règle figée à l'étape 1, AVANT d'avoir vu la moindre donnée scellée. Le bot est VALIDÉ seulement si TOUTES
ces lignes sont vraies sur les données scellées, utilisées une seule fois :

  1. le gain prudent du jour (borne basse à 5 %) est positif ;
  2. le gain bat nettement des entrées au hasard (témoin : valeur p < 0,01 et gain au-dessus de 95 % des témoins) ;
  3. il résiste à la correction du nombre d'essais (Deflated Sharpe Ratio ≥ 0,95 avec TOUS les essais comptés) ;
  4. il survit à des frais plus mauvais que prévu (score encore positif avec le scénario « dur » : spread × 1,5) ;
  5. il ne repose pas sur quelques trades (gain encore positif sans les 1 % meilleurs trades) ;
  6. il ne repose pas sur quelques journées (gain encore positif sans les 5 % meilleures journées) ;
  7. il ne repose pas sur un réglage exact (les réglages voisins gardent l'essentiel du gain, outils/stabilite.py) ;
  8. aucune pratique interdite (§6) ;
  9. les données scellées ont servi une seule fois ;
 10. l'épreuve a été passée dans le testeur MT5 avec le .ex5 final, et ses trades concordent avec le moteur.

Si seule la ligne 10 manque parce qu'elle demande une action que seul le propriétaire peut faire (se connecter
à MT5), le verdict est NON VALIDÉ, avec la mention « en attente du propriétaire ».

    python outils/verdict_final.py rapports/etape10/epreuve_finale.json --sortie rapports/etape10/verdict.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

SEUIL_TEMOIN = 0.01
SEUIL_DSR = 0.95
VALIDE, NON_VALIDE = "VALIDÉ", "NON VALIDÉ"


def _nombre(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v


def _positif(x) -> bool:
    v = _nombre(x)
    return bool(math.isfinite(v) and v > 0)


def calculer_verdict(e: dict) -> dict:
    """e : contenu de rapports/etape10/epreuve_finale.json (chiffres produits par les juges pendant l'ouverture unique)."""
    sc = e.get("score") or {}
    t = e.get("temoin") or {}
    d = e.get("dsr") or {}
    fd = e.get("frais_durs") or {}
    v = e.get("voisins") or {}
    s = e.get("scelle") or {}
    c = e.get("concordance_mt5") or {}
    lignes = []

    def ligne(numero: int, critere: str, ok: bool, detail: str) -> None:
        lignes.append({"numero": numero, "critere": critere, "ok": bool(ok), "detail": detail})

    ok_juge = sc.get("verdict") == "OK"
    ligne(1, "Gain prudent du jour positif", ok_juge and _positif(sc.get("score")),
          f"score = {sc.get('score')} pb du capital par jour (moyenne {sc.get('gain_jour_moyen_pb')})")
    p = _nombre(t.get("p_valeur"))
    bat = math.isfinite(p) and p < SEUIL_TEMOIN and _nombre(t.get("gain_strategie_pb")) > _nombre(t.get("gain_temoin_q95_pb")) \
        and int(t.get("n_tirages") or 0) >= 200
    ligne(2, "Bat nettement des entrées au hasard", bat,
          f"valeur p = {t.get('p_valeur')} ; bot {t.get('gain_strategie_pb')} pb/j, témoins : moyenne "
          f"{t.get('gain_temoin_moyen_pb')}, 95e centile {t.get('gain_temoin_q95_pb')} ({t.get('n_tirages')} tirages)")
    dsr = _nombre(d.get("dsr"))
    ligne(3, "Résiste à la correction du nombre d'essais", math.isfinite(dsr) and dsr >= SEUIL_DSR and int(d.get("n_essais") or 0) >= 1,
          f"Deflated Sharpe Ratio = {d.get('dsr')} avec {d.get('n_essais')} essais comptés")
    ligne(4, "Survit à des frais plus mauvais que prévu", fd.get("verdict") == "OK" and _positif(fd.get("score")),
          f"score avec spread × 1,5 = {fd.get('score')} pb/j")
    ligne(5, "Ne repose pas sur quelques trades", ok_juge and _positif(sc.get("gain_jour_sans_1pct_meilleurs_trades_pb")),
          f"gain sans les 1 % meilleurs trades = {sc.get('gain_jour_sans_1pct_meilleurs_trades_pb')} pb/j")
    ligne(6, "Ne repose pas sur quelques journées", ok_juge and _positif(sc.get("gain_jour_sans_5pct_meilleurs_jours_pb")),
          f"gain sans les 5 % meilleures journées = {sc.get('gain_jour_sans_5pct_meilleurs_jours_pb')} pb/j")
    ligne(7, "Ne repose pas sur un réglage exact", v.get("ok") is True and int(v.get("n_voisins") or 0) >= 2,
          f"{v.get('part_voisins_qui_tiennent')} des {v.get('n_voisins')} réglages voisins gardent au moins la moitié du gain")
    ligne(8, "Aucune pratique interdite", ok_juge, "juge du score : " + str(sc.get("verdict")) + " " + "; ".join(sc.get("raisons", []) or []))
    ligne(9, "Données scellées utilisées une seule fois", int(s.get("ouvertures") or 0) == 1 and s.get("etat") in ("OUVERT", "UTILISE"),
          f"ouvertures : {s.get('ouvertures')} ; état : {s.get('etat')}")
    mt5 = e.get("origine_trades") == "testeur_mt5" and c.get("statut") == "IDENTIQUE"
    ligne(10, "Épreuve passée dans le testeur MT5 avec le .ex5 final", mt5,
          f"origine des trades : {e.get('origine_trades')} ; concordance : {c.get('statut')} {c.get('raison', '')}")
    manquantes = [x["numero"] for x in lignes if not x["ok"]]
    valide = not manquantes
    attente = (manquantes == [10]) and bool(c.get("action_proprietaire"))
    return {"juge": "outils/verdict_final.py", "verdict": VALIDE if valide else NON_VALIDE, "lignes": lignes,
            "lignes_manquantes": manquantes, "en_attente_du_proprietaire": bool(attente),
            "seuils": {"temoin_p": SEUIL_TEMOIN, "dsr": SEUIL_DSR}}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("epreuve")
    p.add_argument("--sortie", default=None)
    a = p.parse_args()
    res = calculer_verdict(json.loads(Path(a.epreuve).read_text(encoding="utf-8")))
    txt = json.dumps(res, indent=1, ensure_ascii=False)
    if a.sortie:
        Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
        Path(a.sortie).write_text(txt, encoding="utf-8")
    for x in res["lignes"]:
        print(("[OUI] " if x["ok"] else "[NON] ") + f"{x['numero']:>2}. {x['critere']} — {x['detail']}")
    print("VERDICT :", res["verdict"] + (" (en attente du propriétaire)" if res["en_attente_du_proprietaire"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
