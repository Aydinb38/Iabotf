#!/usr/bin/env python3
"""Test final unique sur la période de réserve — protocole de docs/nas100/JOURNAL_ESSAIS.md §4.

Quatre modes :
  holdout.py --puissance                  ce que le test peut détecter (calculé sur la période de décision seulement)
  holdout.py --repetition [--out DOSSIER] répétition générale du script sur 2024-01 -> 2025-06 (période déjà vue)
  holdout.py --figer                      écrit les empreintes des fichiers d'entrée (avant le commit du pré-enregistrement)
  holdout.py --unlock-holdout             LE test, une seule fois : 2025-07 -> fin des données, sans autre argument

Garde-fous du mode --unlock-holdout :
  * le pré-enregistrement (§4 du journal) doit exister ; tous les fichiers du projet doivent être enregistrés dans git et
    le commit doit être publié sur le dépôt distant (son identifiant est noté) ;
  * les fichiers d'entrée (données, rapport de la marche avant déjà publié) doivent avoir les empreintes SHA-256 notées
    dans tools/nas100/entrees_figees.json au moment du pré-enregistrement ;
  * un fichier témoin reports/nas100/holdout_ouverture.json est écrit AVANT toute lecture de la réserve ; dès que le
    résultat principal est enregistré, le témoin le note et le script refuse définitivement de tourner à nouveau ;
    si un lancement s'arrête avant (incident), la règle du §4.6 s'applique et la reprise exige --apres-incident ;
  * avant d'afficher quoi que ce soit sur la période de réserve, le script vérifie que les fenêtres de décision
    (2019-01 -> 2025-06) recalculées avec l'historique prolongé sont identiques à celles du rapport déjà publié
    (reports/nas100/wf_hist.json), et que la première fenêtre du test utilise les réglages annoncés d'avance.

Résultat principal : poursuite de la marche avant de wf.py, sans aucune modification (apprentissage 24 mois, test
6 mois, même grille, même critère), coût « hist ». Les analyses secondaires sont descriptives.
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import time
import numpy as np
import pandas as pd
from nasdata import ROOT, HOLDOUT_START
from engine import load_prep
from wf import simulate_all, walk, V1, sharpe, daily_R
from robust import st, show, stitch, sim_set

G0 = pd.Timestamp("2019-01-01")            # début de la période de décision
FIN_TEST = pd.Timestamp("2026-12-01")      # fin (exclue) du test réel : toutes les données des fichiers figés
RISK = 0.5                                 # % du capital risqué par trade dans le compte simulé
DEPOT = 10000.0
PF_MIN = 1.10                              # critère principal : facteur de profit minimal sur la période de réserve
PF_FORT = 1.25                             # au-dessus : « soutien modéré » (lecture graduée du §4.5)
PF_ECHEC = 1.00                            # en dessous : échec
MIN_TRADES, MIN_SEANCES = 100, 300         # en dessous : anomalie, issue NON CONCLUANT (§4.6)
PREMIERE = dict(oos="2025-07-01", k=1.2, sl=0.5, nlook=60, tp=1.0, max_tr=2)    # réglages annoncés d'avance (§4.2)
BOOT = 10000
SEED = 20261215
REPORTS = os.path.join(ROOT, "reports", "nas100")
MARK = os.path.join(REPORTS, "holdout_ouverture.json")
JOURNAL = os.path.join(ROOT, "docs", "nas100", "JOURNAL_ESSAIS.md")
FIGEES = os.path.join(ROOT, "tools", "nas100", "entrees_figees.json")
SUIVIS = ["tools/nas100", "docs/nas100", "MQL5/Experts/IABot/IABot_NAS100.mq5", "tools/mql5emu", "reports/nas100", "research/nas100"]
ENTREES = ["data/nas100/cfd_m1.parquet", "data/nas100/nq_m1.parquet", "data/nas100/es_m1.parquet", "data/nas100/ticks_m1.parquet",
           "data/m1/USTEC_MT5.csv", "data/m1/USTEC_MT5_complet.csv", "reports/nas100/wf_hist.json"]
TICKS = "data/raw/ustech-ticks"            # ticks achat / vente (rejeu) : une empreinte pour l'ensemble des fichiers
CODE = ("tools/nas100/holdout.py", "tools/nas100/wf.py", "tools/nas100/engine.py", "tools/nas100/nasdata.py",
        "tools/nas100/robust.py", "tools/nas100/tick_replay.py", "tools/nas100/holdout_ea.py",
        "MQL5/Experts/IABot/IABot_NAS100.mq5", "docs/nas100/JOURNAL_ESSAIS.md")


class Tee:
    """Copie de la sortie console dans un fichier (publié avec le résultat)."""

    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")
        self.out = sys.stdout

    def write(self, s):
        self.out.write(s)
        self.f.write(s)

    def flush(self):
        self.out.flush()
        self.f.flush()


def account(trades, risk_pct=RISK, depot=DEPOT):
    """Compte simulé : chaque trade risque risk_pct % des capitaux courants. Renvoie (capital final, repli maximal en %)."""
    t = trades.sort_values(["date", "t_in"])
    path = np.concatenate([[depot], depot * np.cumprod(1.0 + t.R.values * risk_pct / 100.0)])
    peak = np.maximum.accumulate(path)
    return float(path[-1]), float(100.0 * ((peak - path) / peak).max())


def max_dd(r):
    """Repli maximal (en %) de chaque ligne de r (rendements du compte par trade)."""
    path = np.concatenate([np.ones((r.shape[0], 1)), np.cumprod(1.0 + r, axis=1)], axis=1)
    peak = np.maximum.accumulate(path, axis=1)
    return 100.0 * ((peak - path) / peak).max(axis=1)


def dd_band(R_src, n, risk_pct=RISK, sims=BOOT, seed=SEED):
    """Repli maximal attendu sur n trades tirés avec remise dans R_src : médiane, 95e et 99e centiles (en %)."""
    rng = np.random.default_rng(seed)
    r = np.asarray(R_src)[rng.integers(0, len(R_src), size=(sims, n))] * risk_pct / 100.0
    return [float(x) for x in np.quantile(max_dd(r), [0.5, 0.95, 0.99])]


def pf_of(r):
    r = np.asarray(r)
    return float(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-12))


def power(src, n, band95, sims=BOOT, seed=SEED):
    """Probabilité de chaque issue du protocole (les DEUX critères) sur n trades tirés avec remise dans la piste de
    décision : avantage identique, divisé par deux (rendements diminués de la moitié de leur moyenne) ou nul (recentrés
    sur zéro). Le repli est celui du compte composé à RISK % par trade, comparé à la bande p95 du protocole."""
    rng = np.random.default_rng(seed)
    ret0, R0 = np.asarray(src.ret.values, dtype=float), np.asarray(src.R.values, dtype=float)
    out = {}
    for name, c in (("avantage_identique", 0.0), ("demi_avantage", 0.5), ("aucun_avantage", 1.0)):
        idx = rng.integers(0, len(ret0), size=(sims, n))
        d = (ret0 - c * ret0.mean())[idx]
        gp = np.where(d > 0, d, 0.0).sum(axis=1)
        gl = -np.where(d < 0, d, 0.0).sum(axis=1)
        pf = gp / np.maximum(gl, 1e-12)
        dd = max_dd((R0 - c * R0.mean())[idx] * RISK / 100.0)
        ok = (pf >= PF_MIN) & (dd <= band95)
        ech = pf < PF_ECHEC
        out[name] = dict(p_reussi=float(ok.mean()), p_echec=float(ech.mean()), p_non_concluant=float((~ok & ~ech).mean()),
                         p_reussi_pf_faible=float((ok & (pf < PF_FORT)).mean()), p_reussi_pf_fort=float((ok & (pf >= PF_FORT)).mean()),
                         p_pf_ge_1_10=float((pf >= PF_MIN).mean()), p_pf_lt_1_00=float(ech.mean()),
                         pf_median=float(np.median(pf)), pf_q05=float(np.quantile(pf, 0.05)), pf_q95=float(np.quantile(pf, 0.95)))
    return out


def git(*args):
    """Sortie d'une commande git ; toute erreur arrête le script (un garde-fou ne doit pas passer sur un échec muet)."""
    r = subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"refus : la commande git {' '.join(args)} a échoué ({r.returncode}) : {r.stderr.strip()}")
    return r.stdout.strip()


def sha(path):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, path), "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def fingerprints():
    """Empreinte SHA-256 et taille de chaque fichier d'entrée ; pour les ticks, une empreinte de l'ensemble (liste triée
    des fichiers avec taille et empreinte). Les fichiers sont lus comme des octets : aucun contenu n'est interprété."""
    out = {}
    for p in ENTREES:
        out[p] = dict(sha256=sha(p), octets=os.path.getsize(os.path.join(ROOT, p)))
    files = sorted(glob.glob(os.path.join(ROOT, TICKS, "**", "*.parquet"), recursive=True))
    h, total = hashlib.sha256(), 0
    for f in files:
        rel = os.path.relpath(f, ROOT)
        size = os.path.getsize(f)
        total += size
        h.update(f"{rel}\t{size}\t{sha(rel)}\n".encode())
    out[TICKS] = dict(sha256=h.hexdigest(), octets=total, fichiers=len(files))
    return out


def check_frozen():
    """Les fichiers d'entrée doivent être ceux du pré-enregistrement. Renvoie les empreintes recalculées."""
    if not os.path.exists(FIGEES):
        raise SystemExit(f"refus : {os.path.relpath(FIGEES, ROOT)} est absent (lancer holdout.py --figer avant le pré-enregistrement)")
    ref = json.load(open(FIGEES, encoding="utf-8"))["entrees"]
    cur = fingerprints()
    bad = [p for p in sorted(set(ref) | set(cur)) if ref.get(p) != cur.get(p)]
    if bad:
        raise SystemExit("refus : des fichiers d'entrée ne sont plus ceux du pré-enregistrement : " + ", ".join(bad))
    return cur


def guards(after_incident):
    if not os.path.exists(JOURNAL) or "\n## 4. Pré-enregistrement" not in open(JOURNAL, encoding="utf-8").read():
        raise SystemExit("refus : le pré-enregistrement (docs/nas100/JOURNAL_ESSAIS.md, section 4) n'existe pas")
    incidents = []
    if os.path.exists(MARK):
        old = json.load(open(MARK, encoding="utf-8"))
        if old.get("resultat_enregistre", True):
            raise SystemExit(f"refus : la période de réserve a déjà été ouverte et son résultat enregistré ({MARK}). "
                             "Elle ne se regarde qu'une fois.")
        if not after_incident:
            raise SystemExit("refus : un lancement précédent s'est arrêté avant d'enregistrer le résultat (incident). Règle du §4.6 : "
                             "décrire l'incident au journal, enregistrer la correction dans git, puis relancer avec --apres-incident.")
        incidents = old.pop("incidents", []) + [old]
    elif after_incident:
        raise SystemExit("refus : --apres-incident ne s'emploie qu'après un lancement interrompu (aucun témoin trouvé)")
    # tout le projet est enregistré dans git (le témoin lui-même est toléré lors d'une reprise après incident)
    dirty = [l for l in git("status", "--porcelain", "--", *SUIVIS).splitlines() if not l.endswith("reports/nas100/holdout_ouverture.json")
             and not l.endswith("reports/nas100/holdout_console.txt")]
    if dirty:
        raise SystemExit("refus : des fichiers du projet ne sont pas enregistrés dans git (le protocole doit être figé avant) :\n" + "\n".join(dirty))
    head = git("rev-parse", "HEAD")
    if len(head) != 40:
        raise SystemExit(f"refus : identifiant de commit inattendu ({head!r})")
    if not git("branch", "-r", "--contains", head):
        raise SystemExit("refus : le commit du pré-enregistrement n'est pas publié sur le dépôt distant (git push d'abord)")
    frozen = check_frozen()
    os.makedirs(REPORTS, exist_ok=True)
    mark = dict(ouverture=time.strftime("%Y-%m-%d %H:%M:%S %z"), commit=head, commande=" ".join(sys.argv), resultat_enregistre=False,
                empreintes={p: sha(p) for p in CODE}, entrees=frozen, incidents=incidents)
    write_mark(mark)
    return mark


def write_mark(mark):
    with open(MARK, "w", encoding="utf-8") as f:
        json.dump(mark, f, ensure_ascii=False, indent=1)


def check_past(tab, start_oos):
    """Les fenêtres antérieures à start_oos doivent être celles du rapport publié avant l'ouverture."""
    ref = json.load(open(os.path.join(REPORTS, "wf_hist.json")))["windows"]
    ref = [w for w in ref if w["oos"] < str(start_oos.date())]
    cur = tab[tab.oos < str(start_oos.date())].to_dict(orient="records")
    if len(ref) != len(cur):
        return False, f"{len(cur)} fenêtres recalculées contre {len(ref)} publiées"
    for a, b in zip(ref, cur):
        same = (a["oos"] == b["oos"] and all(abs(float(a[k]) - float(b[k])) < 1e-12 for k in ("k", "sl", "nlook", "tp", "max_tr"))
                and int(a["n"]) == int(b["n"]) and abs(a["sumR"] - b["sumR"]) < 1e-6)
        if not same:
            return False, f"fenêtre {a['oos']} différente : publiée {a}, recalculée {b}"
    return True, f"{len(ref)} fenêtres antérieures identiques au rapport publié"


def check_first(tab, expected):
    """La première fenêtre du test doit utiliser les réglages écrits d'avance (sélection faite sur des données déjà vues)."""
    w = tab[tab.oos == expected["oos"]]
    if len(w) != 1:
        return False, f"fenêtre {expected['oos']} absente de la marche avant"
    w = w.iloc[0]
    same = all(abs(float(w[k]) - float(expected[k])) < 1e-12 for k in ("k", "sl", "nlook", "tp", "max_tr"))
    got = "k={:g} stop={:g} mémoire={:g} objectif={:g} trades/jour={:g}".format(*(float(w[k]) for k in ("k", "sl", "nlook", "tp", "max_tr")))
    return same, f"première fenêtre {expected['oos']} : {got} ({'réglages annoncés' if same else 'DIFFÉRENTS des réglages annoncés'})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unlock-holdout", action="store_true")
    ap.add_argument("--apres-incident", action="store_true", help="reprise après un lancement interrompu avant le résultat (§4.6)")
    ap.add_argument("--repetition", action="store_true")
    ap.add_argument("--puissance", action="store_true")
    ap.add_argument("--figer", action="store_true", help="écrit tools/nas100/entrees_figees.json (empreintes des fichiers d'entrée)")
    ap.add_argument("--out", default=None, help="dossier de sortie (répétition, puissance) ; le test réel écrit dans reports/nas100")
    a = ap.parse_args()
    if sum([a.unlock_holdout, a.repetition, a.puissance, a.figer]) != 1:
        raise SystemExit("choisir exactement un mode : --puissance, --repetition, --figer ou --unlock-holdout")
    if a.unlock_holdout and a.out:
        raise SystemExit("le test réel ne prend aucun autre argument : il écrit dans reports/nas100")
    if a.apres_incident and not a.unlock_holdout:
        raise SystemExit("--apres-incident ne s'emploie qu'avec --unlock-holdout")
    pd.set_option("display.width", 250)

    if a.figer:
        if os.path.exists(MARK):
            raise SystemExit("refus : la période de réserve a déjà été ouverte ; les empreintes ne se réécrivent plus")
        fp = fingerprints()
        with open(FIGEES, "w", encoding="utf-8") as f:
            json.dump(dict(note="Empreintes SHA-256 des fichiers d'entrée du test final (docs/nas100/JOURNAL_ESSAIS.md §4.1). "
                                "Écrit par holdout.py --figer avant le pré-enregistrement ; vérifié par --unlock-holdout.",
                           entrees=fp), f, ensure_ascii=False, indent=1)
        for p, v in fp.items():
            print(f"  {p:<34s} {v['octets']:>13,d} octets  sha256 {v['sha256']}" + (f"  ({v['fichiers']} fichiers)" if "fichiers" in v else ""))
        print(f"écrit : {os.path.relpath(FIGEES, ROOT)}")
        return 0

    if a.puissance:
        combos, res, dates = simulate_all("hist", str(HOLDOUT_START.date()), journal=False)
        tab, oos = walk(combos, res, dates, last=str(HOLDOUT_START.date()))
        base = oos[oos.date >= G0]
        print(f"source : {len(base)} trades de la période de décision (FP {pf_of(base.ret.values):.2f})")
        print("issues avec les DEUX critères (FP >= 1,10 et repli <= p95), en % : avantage intact / divisé par deux / nul")
        out = {}
        for n in (100, 120, 140, 160, 180, 200, 220):
            band = dd_band(base.R.values, n)
            pw = power(base, n, band[1])
            out[str(n)] = dict(puissance=pw, repli_median=band[0], repli_p95=band[1], repli_p99=band[2])
            f3 = lambda key: " / ".join(f"{100 * pw[h][key]:.0f}" for h in ("avantage_identique", "demi_avantage", "aucun_avantage"))
            print(f"  {n:3d} trades : RÉUSSI {f3('p_reussi')} | NON CONCLUANT {f3('p_non_concluant')} | ÉCHEC {f3('p_echec')} | "
                  f"RÉUSSI avec FP < {PF_FORT:.2f} : {f3('p_reussi_pf_faible')} ; avec FP >= {PF_FORT:.2f} : {f3('p_reussi_pf_fort')} | "
                  f"repli à {RISK} % de risque : médiane {band[0]:.1f} %, p95 {band[1]:.1f} %, p99 {band[2]:.1f} %")
        if a.out:
            os.makedirs(a.out, exist_ok=True)
            with open(os.path.join(a.out, "holdout_puissance.json"), "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, indent=1)
        return 0

    real = a.unlock_holdout
    if real:
        mark = guards(a.apres_incident)
        start_oos, end, outdir = HOLDOUT_START, FIN_TEST, REPORTS
        expected = PREMIERE
    else:
        mark = None
        start_oos, end = pd.Timestamp("2024-01-01"), HOLDOUT_START
        outdir = a.out or os.path.join(os.environ.get("TMPDIR", "/tmp"), "holdout_repetition")
        ref = [w for w in json.load(open(os.path.join(REPORTS, "wf_hist.json")))["windows"] if w["oos"] == "2024-01-01"][0]
        expected = {k: ref[k] for k in ("oos", "k", "sl", "nlook", "tp", "max_tr")}
    os.makedirs(outdir, exist_ok=True)
    sys.stdout = Tee(os.path.join(outdir, "holdout_console.txt" if real else "holdout_repetition_console.txt"))
    if real:
        print(f"témoin d'ouverture écrit : {os.path.relpath(MARK, ROOT)} (commit {mark['commit']}, publié sur le dépôt distant ; "
              f"{len(mark['entrees'])} entrées conformes aux empreintes figées)")
    else:
        print("RÉPÉTITION GÉNÉRALE sur une période déjà vue : aucune donnée de la période de réserve n'est lue.")
    end_s = str(end.date())

    combos, res, dates = simulate_all("hist", end_s, journal=False, unlock=real)
    tab, oos = walk(combos, res, dates, last=end_s)
    ok, msg = check_past(tab, start_oos)
    print("contrôle de procédure :", msg)
    ok1, msg1 = check_first(tab, expected)
    print("contrôle de procédure :", msg1)
    if not (ok and ok1):
        raise SystemExit("ARRÊT avant tout affichage du résultat : la marche avant recalculée ne reproduit pas ce qui était annoncé "
                         "(anomalie de procédure, règle du §4.6).")

    th = tab[tab.oos >= str(start_oos.date())]
    H = oos[oos.date >= start_oos].copy()                           # trades du test
    D = oos[(oos.date >= G0) & (oos.date < start_oos)]              # piste de décision (source du tirage)
    hd = dates[(dates >= start_oos) & (dates < end)]
    last_day = hd.max() if len(hd) else None
    out = dict(mode="test final" if real else "répétition", periode=[str(start_oos.date()), str(last_day.date()) if last_day is not None else None],
               seances=int(len(hd)), risque_pct=RISK, depot=DEPOT, controle_procedure=[msg, msg1], ouverture=mark)

    # ------------------------------------------------------------------ résultat principal (calculé et enregistré avant tout affichage)
    s = st(H, "fenêtres du test")
    dr = daily_R(H, hd)
    final, dd = account(H)
    band = dd_band(D.R.values, max(len(H), 1))
    s.update(sharpe_R=float(sharpe(dr.values)), capital_final=final, rendement_pct=100 * (final / DEPOT - 1), repli_max_pct=dd,
             repli_bande=dict(median=band[0], p95=band[1], p99=band[2]), trades_par_seance=len(H) / max(len(hd), 1))
    pf = s.get("pf", float("nan"))
    c1, c2 = bool(pf >= PF_MIN), bool(dd <= band[1])
    anomalie = None
    if real and (len(H) < MIN_TRADES or len(hd) < MIN_SEANCES):
        anomalie = f"{len(H)} trades et {len(hd)} séances (minimum annoncé : {MIN_TRADES} trades, {MIN_SEANCES} séances)"
        verdict = "NON CONCLUANT"
    elif c1 and c2:
        verdict = "RÉUSSI"
    elif pf < PF_ECHEC:
        verdict = "ÉCHEC"
    else:
        verdict = "NON CONCLUANT"
    out["principal"] = dict(s, fenetres=th.to_dict(orient="records"), critere_pf=c1, critere_repli=c2, anomalie=anomalie, verdict=verdict)
    cols = ["win", "date", "t_in", "t_out", "dir", "entry", "exit", "sld", "reason", "ret", "R"]
    H[cols].to_csv(os.path.join(outdir, "holdout_trades.csv"), index=False)
    name = "holdout.json" if real else "holdout_repetition.json"

    def save():
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1, default=float)

    save()                                       # le résultat principal est écrit avant tout affichage et toute analyse secondaire
    if real:
        mark["resultat_enregistre"] = True       # à partir d'ici, plus aucune nouvelle exécution n'est possible
        write_mark(mark)

    print(f"\n== RÉSULTAT PRINCIPAL : marche avant poursuivie, {start_oos.date()} -> {last_day.date()} ({len(hd)} séances) ==")
    print(th.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print(show(s))
    print(f"  compte simulé {DEPOT:.0f} à {RISK} % de risque par trade : capital final {final:.0f} ({s['rendement_pct']:+.1f} %), "
          f"repli maximal {dd:.1f} % ; bande attendue pour {len(H)} trades : médiane {band[0]:.1f} %, p95 {band[1]:.1f} %, p99 {band[2]:.1f} %")
    if anomalie:
        print(f"  ANOMALIE : {anomalie} -> issue NON CONCLUANT quelle que soit la valeur des critères")
    print(f"  critères : FP >= {PF_MIN:.2f} : {'oui' if c1 else 'non'} ({pf:.3f}) ; repli <= p95 : {'oui' if c2 else 'non'} "
          f"({dd:.1f} % contre {band[1]:.1f} %)  ->  TEST DE RÉSERVE : {verdict}")

    # ------------------------------------------------------------------ analyses secondaires (descriptives)
    print("\n== ANALYSES SECONDAIRES (descriptives, sans effet sur l'issue) ==")
    sec = {}
    out["secondaires"] = sec

    def bloc(titre, fn):
        """Une analyse secondaire qui échoue est signalée et n'empêche ni les suivantes ni l'écriture du rapport."""
        try:
            fn()
        except Exception as e:
            sec.setdefault("erreurs", {})[titre] = repr(e)
            print(f"  [{titre}] non calculé : {e!r}")
        save()

    def decoupages():
        for d, lab in ((1, "achats"), (-1, "ventes")):
            sec[lab] = st(H[H.dir == d], lab)
            print(show(sec[lab]))
        for rz, lab in ((1, "sortie horaire 15:55"), (2, "sortie suiveuse"), (3, "stop de protection"), (4, "objectif")):
            x = H[H.reason == rz]
            sec[lab] = dict(n=int(len(x)), sumR=float(x.R.sum()), part_pct=float(100 * len(x) / max(len(H), 1)))
            print(f"  {lab:<46s} n={len(x):4d}  ({sec[lab]['part_pct']:.0f} % des trades)  somme={x.R.sum():+7.1f} R")
        if real:
            seg = H[H.date >= pd.Timestamp("2026-07-01")]
            sec["apres_date_de_connaissances"] = st(seg, "2026-07 -> fin (après la date de connaissances ; descriptif)")
            print(show(sec["apres_date_de_connaissances"]))
        b5 = H.sort_values("ret", ascending=False)
        sec["sans_top5pct"] = st(b5.iloc[int(np.ceil(len(b5) * 0.05)):], "sans les 5 % meilleurs trades")
        print(show(sec["sans_top5pct"]))
        m = H.assign(mois=pd.DatetimeIndex(H.date).strftime("%Y-%m")).groupby("mois").R.agg(["count", "sum"])
        sec["mois"] = {k: dict(n=int(v["count"]), sumR=float(v["sum"]), pct=float(v["sum"] * RISK)) for k, v in m.iterrows()}
        print(f"  par mois (R, soit x{RISK} % du capital) : " + "  ".join(f"{k}:{v['sum']:+.1f}R/{int(v['count'])}" for k, v in m.iterrows()))

    def grille():
        t1, _ = res[tuple(V1.values())]
        sec["v1_fixe"] = st(t1[(t1.date >= start_oos) & (t1.date < end)], "paramètres fixes v1")
        print(show(sec["v1_fixe"]))
        pfs = []
        for c in combos:
            t, _ = res[tuple(c.values())]
            x = t[(t.date >= start_oos) & (t.date < end)].ret.values
            pfs.append(pf_of(x) if len(x) else np.nan)
        pfs = np.array(pfs)
        sec["grille"] = dict(n=len(pfs), part_rentable=float(np.nanmean(pfs > 1)), pf_median=float(np.nanmedian(pfs)),
                             pf_min=float(np.nanmin(pfs)), pf_max=float(np.nanmax(pfs)))
        print(f"  grille complète sur la période du test : {100 * sec['grille']['part_rentable']:.0f} % des {len(pfs)} combinaisons rentables ; "
              f"FP médian {sec['grille']['pf_median']:.2f}, min {sec['grille']['pf_min']:.2f}, max {sec['grille']['pf_max']:.2f}")

    needed = sorted({(w.k, w.sl, int(w.nlook), w.tp, int(w.max_tr)) for _, w in th.iterrows()})

    def couts_et_retards():
        P = load_prep("2011-01-01", end_s, cost="hist", unlock_holdout=real)
        sec["couts"] = {}
        for x in (1.5, 2.0, 3.0):
            rs = sim_set(P, needed, sp_mult=x, slip_pts=0.25 * x, sslip_pts=0.5 * x)
            sec["couts"][str(x)] = st(stitch(th, rs, end_s), f"coûts x{x}")
            print(show(sec["couts"][str(x)]))
        sec["retard"] = {}
        for xl in (1, 2, 5):
            rs = sim_set(P, needed, xlag=xl)
            sec["retard"][str(xl)] = st(stitch(th, rs, end_s), f"exécution retardée de {xl} min")
            print(show(sec["retard"][str(xl)]))

    def contrats(fut):
        def f():
            Pf = load_prep("2012-06-01", end_s, cost="rel", name=fut, unlock_holdout=real)
            rs = sim_set(Pf, needed)
            x = stitch(th, rs, end_s)
            lastf = Pf.dates[-1].date()
            sec.setdefault("contrats_a_terme", {})[fut] = dict(st(x, f"{fut.upper()} — mêmes paramètres (données jusqu'au {lastf})"),
                                                               fin_donnees=str(lastf))
            print(show(sec["contrats_a_terme"][fut]))
        return f

    def piste():
        allt = oos[oos.date >= G0]
        sec["piste_complete"] = st(allt, f"hors échantillon complet {G0.date()} -> {last_day.date()} (descriptif : aucune porte n'y est recalculée)")
        print(show(sec["piste_complete"]))

    bloc("découpages", decoupages)
    bloc("grille", grille)
    bloc("coûts et retards", couts_et_retards)
    bloc("contrat NQ", contrats("nq"))
    bloc("contrat ES", contrats("es"))
    bloc("piste complète", piste)
    save()
    print(f"\nécrit : {os.path.join(outdir, name)}, holdout_trades.csv et la copie de la sortie console")
    return 0


if __name__ == "__main__":
    sys.exit(main())
