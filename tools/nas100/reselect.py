#!/usr/bin/env python3
"""Re-sélection semestrielle des réglages du robot (marche avant), prévue début janvier et début juillet.

Sans objet depuis l'échec du test final (docs/nas100/RAPPORT_FINAL.md) : conservé pour la traçabilité ; les réglages
produits ne doivent pas être utilisés, ni en réel ni en démonstration.

Même procédure que wf.py, sans rien changer : apprentissage sur les 24 mois qui précèdent le semestre, grille de
108 combinaisons, critère = Sharpe des résultats journaliers en R (au moins 60 trades). Le script indique le semestre
couvert par les données disponibles, les cinq réglages choisis, et (avec --presets) réécrit les trois profils
MQL5/Presets/IABot_NAS100_*.set.

La période de réserve n'est lue que si le test final a déjà eu lieu (fichier reports/nas100/holdout_ouverture.json) :
avant, le script s'arrête au 2025-07-01 comme toute la recherche. Rien n'est ajouté au journal des essais : ce n'est
pas un essai, c'est l'application de la règle de sélection déjà figée.

usage: reselect.py [--end AAAA-MM-JJ] [--presets]
"""
import argparse
import sys
import pandas as pd
from nasdata import HOLDOUT_START, holdout_opened, load_bars, session_kind
from wf import simulate_all, walk


def semester_start(d):
    return pd.Timestamp(d.year, 1 if d.month <= 6 else 7, 1)


def missing_sessions(last_day, upto):
    """Séances normales (calendrier) strictement après last_day et strictement avant upto."""
    days = pd.date_range(last_day + pd.Timedelta(days=1), upto - pd.Timedelta(days=1), freq="D")
    if len(days) == 0:
        return 0
    return int((session_kind(days) == 0).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default=None, help="fin des données à utiliser (exclue) ; défaut : tout ce qui est disponible")
    ap.add_argument("--presets", action="store_true", help="réécrire les profils MQL5/Presets/IABot_NAS100_*.set")
    a = ap.parse_args()
    opened = holdout_opened()
    if a.end is None:
        if opened:
            last_bar = load_bars("cfd", unlock_holdout=True).index[-1]
            end = (last_bar + pd.Timedelta(hours=6)).normalize() + pd.Timedelta(days=1)
        else:
            end = HOLDOUT_START
    else:
        end = pd.Timestamp(a.end)
    if end > HOLDOUT_START and not opened:
        raise SystemExit("refus : la période de réserve n'a pas encore été ouverte par le test final (tools/nas100/holdout.py).")
    unlock = end > HOLDOUT_START
    end_s = str(end.date())

    combos, res, dates = simulate_all("hist", end_s, journal=False, unlock=unlock)
    last_day = dates.max()
    # semestre le plus récent dont la fenêtre d'apprentissage (24 mois) est complète dans les données
    nxt = semester_start(last_day) + pd.DateOffset(months=6)
    w = nxt if missing_sessions(last_day, nxt) == 0 else semester_start(last_day)
    is0 = w - pd.DateOffset(months=24)
    tab, _ = walk(combos, res, dates, first_oos=str(w.date()), last=str((w + pd.DateOffset(months=6)).date()))
    r = tab.iloc[0]
    wend = w + pd.DateOffset(months=6) - pd.Timedelta(days=1)
    print(f"données : séances jusqu'au {last_day.date()}")
    print(f"semestre réglé : {w.date()} -> {wend.date()} (apprentissage {is0.date()} -> {(w - pd.Timedelta(days=1)).date()}, "
          f"Sharpe d'apprentissage {r.is_sharpe:.2f})")
    print(f"réglages : InpBandK={r.k:g}  InpNoiseDays={int(r.nlook)}  InpStopMult={r.sl:g}  InpTargetMult={r.tp:g}  InpMaxTradesPerDay={int(r.max_tr)}")
    print("rappel : re-sélection sans objet depuis l'échec du test final (docs/nas100/RAPPORT_FINAL.md)")
    if w != nxt:
        print(f"prochaine re-sélection : le {nxt.date()}, quand les données iront jusqu'au {(nxt - pd.Timedelta(days=1)).date()} "
              f"(il manque {missing_sessions(last_day, nxt)} séance(s)).")
    else:
        print(f"prochaine re-sélection : le {(w + pd.DateOffset(months=6)).date()}.")
    if a.presets:
        from make_presets import write_presets
        write_presets(r.k, int(r.nlook), r.sl, r.tp, int(r.max_tr),
                      note=f"reglages du semestre {w.date()} (apprentissage {is0.date()} -> {(w - pd.Timedelta(days=1)).date()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
