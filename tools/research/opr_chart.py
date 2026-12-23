#!/usr/bin/env python3
"""Graphique des résultats de l'OPR dynamique : courbe de capital et rendement de chaque mois.

Lit les rendements journaliers écrits par opr_dyn_report.py (--csv) et produit une image PNG.
usage : opr_chart.py results/opr/US100_jours.csv results/opr/US100_capital.png [capital de départ]
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates      # noqa: E402
import matplotlib.pyplot as plt        # noqa: E402
import numpy as np                     # noqa: E402
import pandas as pd                    # noqa: E402

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, RED = "#257de0", "#ec4647"       # paire validée (daltonisme, contraste) ; le signe est aussi donné par la position
PERIODS = [("Mise au point", "2013-01-01"), ("Validation", "2020-01-01"), ("Test final", "2024-01-01")]


def fr(x):
    return f"{x:,.0f}".replace(",", "\u202f")


def main():
    src, dst = sys.argv[1], sys.argv[2]
    start = float(sys.argv[3]) if len(sys.argv) > 3 else 10000.0
    r = pd.read_csv(src, parse_dates=["date"]).set_index("date")["rendement"]
    eq = start * (1.0 + r).cumprod()
    mon = ((1.0 + r).groupby([r.index.year, r.index.month]).prod() - 1.0) * 100.0
    mdate = pd.to_datetime([f"{y}-{m:02d}-15" for y, m in mon.index])

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK2})
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7.2), dpi=200, sharex=True, gridspec_kw={"height_ratios": [1.7, 1.0], "hspace": 0.16})
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(left=0.075, right=0.94, top=0.86, bottom=0.07)
    fig.text(0.075, 0.955, f"IABot OPR sur US100 : {fr(start)} au départ, profil Équilibré", fontsize=14, fontweight="bold", color=INK, ha="left")
    fig.text(0.075, 0.915, "Backtest de la configuration gelée fin 2023, spread de 0,5 pb, gains réinvestis. "
             "Les années 2024-2026 n'ont servi à régler aucun paramètre.", fontsize=9.5, color=INK2, ha="left")

    # capital (échelle logarithmique : une même pente = un même rendement)
    a1.plot(eq.index, eq.values, color=BLUE, lw=2.0, solid_joinstyle="round", solid_capstyle="round")
    a1.set_yscale("log")
    ticks = [t for t in (5000, 10000, 20000, 50000, 100000, 200000, 500000) if eq.min() * 0.75 <= t <= eq.max() * 1.6]
    a1.set_yticks(ticks)
    a1.set_yticklabels([fr(t) for t in ticks])
    a1.minorticks_off()
    a1.set_ylim(eq.min() * 0.8, eq.max() * 3.4)
    a1.set_title("Capital (échelle logarithmique)", loc="left", fontsize=10, color=INK2, pad=6)
    a1.scatter([eq.index[-1]], [eq.iloc[-1]], s=42, color=BLUE, edgecolor="white", linewidth=2, zorder=5)
    a1.annotate(fr(eq.iloc[-1]), (eq.index[-1], eq.iloc[-1]), xytext=(0, 10), textcoords="offset points", ha="center", va="bottom",
                fontsize=10, fontweight="bold", color=INK)
    top = a1.get_ylim()[1]
    edges = [pd.Timestamp(d) for _, d in PERIODS] + [eq.index[-1]]
    for i, (name, _) in enumerate(PERIODS):
        if i > 0:
            for ax in (a1, a2):
                ax.axvline(edges[i], color=INK2, lw=1.5, ls=(0, (6, 4)), zorder=1)
        seg = r[(r.index >= edges[i]) & (r.index < (edges[i + 1] if i < len(PERIODS) - 1 else edges[i + 1] + pd.Timedelta(days=1)))]
        yrs = max((seg.index[-1] - seg.index[0]).days / 365.25, 1e-9)
        cagr = ((1.0 + seg).prod() ** (1.0 / yrs) - 1.0) * 100.0
        mid = edges[i] + (edges[i + 1] - edges[i]) / 2
        a1.text(mid, top / 1.15, f"{name}\n{seg.index[0].year}-{seg.index[-1].year} : {cagr:+.0f} % par an".replace(".", ","),
                ha="center", va="top", fontsize=9, color=INK, linespacing=1.4)

    # rendement de chaque mois
    w = 21
    pos = mon.values >= 0
    a2.bar(mdate[pos], mon.values[pos], width=w, color=BLUE, linewidth=0)
    a2.bar(mdate[~pos], mon.values[~pos], width=w, color=RED, linewidth=0)
    a2.axhline(0, color=AXIS, lw=0.8)
    share = int(round(pos.mean() * 100))
    a2.set_title(f"Rendement de chaque mois (%) : {int(pos.sum())} mois gagnants sur {len(mon)} ({share} %), "
                 f"médiane {np.median(mon.values):+.1f} %".replace(".", ","), loc="left", fontsize=10, color=INK2, pad=6)
    lim = float(np.ceil(np.abs(mon.values).max() / 5.0) * 5.0)
    a2.set_ylim(-lim, lim)
    a2.set_yticks(np.arange(-lim, lim + 0.1, 5.0))
    a2.set_yticklabels([f"{v:+.0f}" if v else "0" for v in np.arange(-lim, lim + 0.1, 5.0)])
    ib, iw = int(np.argmax(mon.values)), int(np.argmin(mon.values))
    for i, va in ((ib, "top"), (iw, "bottom")):
        a2.annotate(f"{mon.values[i]:+.1f} %".replace(".", ","), (mdate[i], mon.values[i]), xytext=(7, 0), textcoords="offset points",
                    ha="left", va=va, fontsize=8.5, color=INK)

    for ax in (a1, a2):
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
    a2.xaxis.set_major_locator(mdates.YearLocator())
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    a2.set_xlim(eq.index[0] - pd.Timedelta(days=45), eq.index[-1] + pd.Timedelta(days=75))
    fig.savefig(dst, facecolor="white")
    print("écrit", dst, f"capital final {eq.iloc[-1]:.0f}")


if __name__ == "__main__":
    main()
