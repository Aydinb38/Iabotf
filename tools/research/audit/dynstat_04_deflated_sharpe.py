"""dynstat 4 - multiple testing: Probabilistic / Deflated Sharpe Ratio (Bailey & Lopez de Prado 2012, 2014) of the paper
configuration ("now" costs, US100, sizing 2 % / max 4).

The dispersion of the Sharpe ratio across the trials is measured on DESIGN (2013-2019) with a neighbourhood grid:
    G60  : vm {0.5, 0.75, 1, 1.25, 1.5} x lookback {7, 14, 30, 60} x decision step {15, 30, 60}       (60 configurations)
    G240 : G60 x exit rule {paper (3), band only (1), anchored average only (2), hold to the close (0)}   (240)
N = 1 (configuration fixed a priori from the paper) and N = 250 (worst case: the best of 250 variants was kept).

    PSR(SR*) = Phi( (SR - SR*) sqrt(T - 1) / sqrt(1 - skew SR + (kurt - 1) / 4 SR^2) )        SR per day, T days
    SR*      = sqrt(V) ((1 - g) Phi^-1(1 - 1/N) + g Phi^-1(1 - 1/(N e)))                         V = variance of the trial SRs

    python3 tools/research/audit/dynstat_04_deflated_sharpe.py
"""
import itertools
import math

import numpy as np
import pandas as pd
from scipy import stats as sps

import dynstat_common as C

G = 0.5772156649015329
VMS = (0.5, 0.75, 1.0, 1.25, 1.5)
LOOKBACKS = (7, 14, 30, 60)
STEPS = (15, 30, 60)
TRAILS = (3, 1, 2, 0)
N_WORST = 250


def psr(sr, n, skew, kurt, sr_star=0.0):
    v = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    return float(sps.norm.cdf((sr - sr_star) * math.sqrt(n - 1.0) / math.sqrt(v)))


def expected_max(n_trials, var_sr):
    if n_trials <= 1:
        return 0.0
    return float(math.sqrt(var_sr) * ((1.0 - G) * sps.norm.ppf(1.0 - 1.0 / n_trials) + G * sps.norm.ppf(1.0 - 1.0 / (n_trials * math.e))))


def min_trl(sr, skew, kurt, sr_star, prob=0.95):
    if not sr > sr_star:
        return float("inf")
    v = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    return float(1.0 + v * (sps.norm.ppf(prob) / (sr - sr_star)) ** 2)


def moments(x):
    x = np.asarray(x, dtype=float)
    return dict(sr=float(x.mean() / x.std(ddof=1)), skew=float(sps.skew(x)), kurt=float(sps.kurtosis(x, fisher=False)), n=int(len(x)))


def main():
    B = C.Base()
    F = C.Fast(B)
    S = B.S
    lev = B.lev()
    mask = B.masks["ALL"]
    pos = {p: np.flatnonzero(S.ok & B.masks[p]) for p in C.PERIODS}
    bands = {}
    rows = []
    series = {}
    for lb_, vm, step, trail in itertools.product(LOOKBACKS, VMS, STEPS, TRAILS):
        if (lb_, vm) not in bands:
            bands[(lb_, vm)] = S.noise_bands(lb_, vm)
        ub, lb = bands[(lb_, vm)]
        s, n = F.day_sums(ub, lb, mask, step=step, xstep=step, trail=trail)
        r = dict(lookback=lb_, vm=vm, step=step, trail=trail)
        for p, idx in pos.items():
            x = s[idx] * lev[idx]
            r[f"sharpe_{p}"] = C.sharpe(x); r[f"bp_{p}"] = float(s[idx].sum() / max(n[idx].sum(), 1) * 1e4); r[f"n_{p}"] = int(n[idx].sum())
        rows.append(r)
        series[(lb_, vm, step, trail)] = s[pos["DESIGN"]] * lev[pos["DESIGN"]]
    g = pd.DataFrame(rows)
    paper = g[(g.lookback == 14) & (g.vm == 1.0) & (g.step == 30) & (g.trail == 3)].iloc[0]
    tr = B.run(period="ALL"); dr = B.daily(tr, "ALL")
    for p in pos:                                   # the grid cell of the paper configuration is the audited run
        assert abs(paper[f"sharpe_{p}"] - C.sharpe(C.split(dr, p).values)) < 1e-9
    g60 = g[g.trail == 3]
    out = {"grid": {}, "dsr": {}}
    print("=== neighbourhood grid, annualised Sharpe on DESIGN (rows: lookback, columns: vm; one block per decision step; paper exit rule)")
    for step in STEPS:
        t = g60[g60.step == step].pivot(index="lookback", columns="vm", values="sharpe_DESIGN")
        print(f"  step {step} min\n" + "\n".join("    " + ln for ln in t.round(2).to_string().split("\n")))
    print("=== the same grid on VALID (not used for the dispersion)")
    for step in STEPS:
        t = g60[g60.step == step].pivot(index="lookback", columns="vm", values="sharpe_VALID")
        print(f"  step {step} min\n" + "\n".join("    " + ln for ln in t.round(2).to_string().split("\n")))
    for name, gg in (("G60", g60), ("G240", g)):
        sd_ = gg["sharpe_DESIGN"].values
        keys = [(r.lookback, r.vm, r.step, r.trail) for r in gg.itertuples()]
        M = np.vstack([series[k] for k in keys])
        cc = np.corrcoef(M)
        avg_corr = float((cc.sum() - len(keys)) / (len(keys) * (len(keys) - 1)))
        rank = int((sd_ > paper["sharpe_DESIGN"]).sum()) + 1
        best = gg.loc[gg["sharpe_DESIGN"].idxmax()]
        rho_dv = float(sps.spearmanr(gg["sharpe_DESIGN"], gg["sharpe_VALID"])[0])
        info = dict(n=int(len(gg)), mean=float(sd_.mean()), sd=float(sd_.std(ddof=1)), var_annual=float(sd_.var(ddof=1)), min=float(sd_.min()),
                    p25=float(np.quantile(sd_, 0.25)), median=float(np.median(sd_)), p75=float(np.quantile(sd_, 0.75)), max=float(sd_.max()),
                    share_positive_pct=float((sd_ > 0).mean() * 100), share_above_0_5_pct=float((sd_ > 0.5).mean() * 100), share_above_1_pct=float((sd_ > 1.0).mean() * 100),
                    paper_rank=rank, paper_pctile=C.pctile_of(paper["sharpe_DESIGN"], sd_), avg_pairwise_corr=avg_corr,
                    effective_trials_of_250=float(avg_corr + (1 - avg_corr) * N_WORST),
                    best=dict(lookback=int(best.lookback), vm=float(best.vm), step=int(best.step), trail=int(best.trail), sharpe_DESIGN=float(best.sharpe_DESIGN),
                              sharpe_VALID=float(best.sharpe_VALID)),
                    valid_mean=float(gg["sharpe_VALID"].mean()), valid_sd=float(gg["sharpe_VALID"].std(ddof=1)), valid_min=float(gg["sharpe_VALID"].min()),
                    valid_max=float(gg["sharpe_VALID"].max()), spearman_design_valid=rho_dv,
                    valid_of_design_top10pct=float(gg.nlargest(max(1, len(gg) // 10), "sharpe_DESIGN")["sharpe_VALID"].mean()),
                    valid_of_design_bottom10pct=float(gg.nsmallest(max(1, len(gg) // 10), "sharpe_DESIGN")["sharpe_VALID"].mean()))
        out["grid"][name] = info
        print(f"\n=== {name}: {info['n']} configurations on DESIGN: Sharpe mean {info['mean']:.2f}, sd {info['sd']:.3f} (variance {info['var_annual']:.4f}), "
              f"min {info['min']:.2f}, quartiles {info['p25']:.2f} / {info['median']:.2f} / {info['p75']:.2f}, max {info['max']:.2f}")
        print(f"  positive {info['share_positive_pct']:.0f} %, > 0.5: {info['share_above_0_5_pct']:.0f} %, > 1: {info['share_above_1_pct']:.0f} %; "
              f"paper configuration {paper['sharpe_DESIGN']:.2f} = rank {rank}/{info['n']} (percentile {info['paper_pctile']:.0f})")
        print(f"  best on DESIGN: lookback {info['best']['lookback']}, vm {info['best']['vm']}, step {info['best']['step']}, exit {info['best']['trail']}: "
              f"DESIGN {info['best']['sharpe_DESIGN']:.2f} -> VALID {info['best']['sharpe_VALID']:.2f}")
        print(f"  average pairwise correlation of the daily returns {avg_corr:.2f} -> about {info['effective_trials_of_250']:.0f} independent trials out of {N_WORST}")
        print(f"  VALID Sharpe of the same grid: mean {info['valid_mean']:.2f}, sd {info['valid_sd']:.2f}, min {info['valid_min']:.2f}, max {info['valid_max']:.2f}; "
              f"rank correlation DESIGN / VALID {rho_dv:+.2f}; top 10 % on DESIGN -> VALID {info['valid_of_design_top10pct']:.2f}, bottom 10 % -> {info['valid_of_design_bottom10pct']:.2f}")
    # by parameter (G60)
    print("\n=== mean Sharpe by parameter value (G60, DESIGN | VALID)")
    out["grid"]["by_parameter"] = {}
    for col in ("vm", "lookback", "step"):
        t = g60.groupby(col)[["sharpe_DESIGN", "sharpe_VALID"]].mean()
        out["grid"]["by_parameter"][col] = {str(k): dict(design=float(v.sharpe_DESIGN), valid=float(v.sharpe_VALID)) for k, v in t.iterrows()}
        print(f"  {col}: " + "; ".join(f"{k}: {v.sharpe_DESIGN:.2f} | {v.sharpe_VALID:.2f}" for k, v in t.iterrows()))
    t = g.groupby("trail")[["sharpe_DESIGN", "sharpe_VALID"]].mean()
    out["grid"]["by_parameter"]["trail"] = {str(k): dict(design=float(v.sharpe_DESIGN), valid=float(v.sharpe_VALID)) for k, v in t.iterrows()}
    print("  exit rule (G240; 3 paper, 1 band, 2 average, 0 hold): " + "; ".join(f"{k}: {v.sharpe_DESIGN:.2f} | {v.sharpe_VALID:.2f}" for k, v in t.iterrows()))
    # ---- PSR / DSR of the paper configuration
    print("\n=== Probabilistic / Deflated Sharpe Ratio of the paper configuration")
    print("  period  days  SR/yr  skew  kurt | PSR(0)=DSR N=1 | N=250, V of G60: SR* / DSR | N=250, V of G240: SR* / DSR | N=250 unrelated strategies: SR* / DSR | minTRL days (N=1 / N=250 G240)")
    for p in ("DESIGN", "VALID", "ALL"):
        x = C.split(dr, p).values
        m = moments(x)
        res = dict(days=m["n"], sharpe_ann=m["sr"] * math.sqrt(C.PPY), skew=m["skew"], kurt=m["kurt"], psr0=psr(m["sr"], m["n"], m["skew"], m["kurt"], 0.0),
                   min_trl_days_n1=min_trl(m["sr"], m["skew"], m["kurt"], 0.0))
        for name in ("G60", "G240"):
            v_d = out["grid"][name]["var_annual"] / C.PPY
            sr0 = expected_max(N_WORST, v_d)
            res[f"sr0_ann_{name}"] = sr0 * math.sqrt(C.PPY); res[f"dsr_{name}"] = psr(m["sr"], m["n"], m["skew"], m["kurt"], sr0)
            res[f"min_trl_days_{name}"] = min_trl(m["sr"], m["skew"], m["kurt"], sr0)
            # sensitivity to the number of trials
            res[f"dsr_by_N_{name}"] = {N: psr(m["sr"], m["n"], m["skew"], m["kurt"], expected_max(N, v_d)) for N in (1, 5, 10, 25, 60, 100, 250, 1000)}
        sr0u = expected_max(N_WORST, 1.0 / (m["n"] - 1.0))          # sampling variance of the Sharpe of an unskilled strategy over the same days
        res["sr0_ann_unrelated"] = sr0u * math.sqrt(C.PPY); res["dsr_unrelated"] = psr(m["sr"], m["n"], m["skew"], m["kurt"], sr0u)
        out["dsr"][p] = res
        print(f"  {p:<6s} {m['n']:5d}  {res['sharpe_ann']:5.2f} {m['skew']:5.2f} {m['kurt']:5.1f} | {res['psr0']:.4f}         | {res['sr0_ann_G60']:.2f} / {res['dsr_G60']:.4f}"
              f"           | {res['sr0_ann_G240']:.2f} / {res['dsr_G240']:.4f}            | {res['sr0_ann_unrelated']:.2f} / {res['dsr_unrelated']:.4f}"
              f"                       | {res['min_trl_days_n1']:.0f} / {res['min_trl_days_G240']:.0f}")
    print("  DSR of DESIGN by number of trials (V of G240): " + ", ".join(f"N={k}: {v:.3f}" for k, v in out["dsr"]["DESIGN"]["dsr_by_N_G240"].items()))
    print("  DSR of DESIGN by number of trials (V of G60):  " + ", ".join(f"N={k}: {v:.3f}" for k, v in out["dsr"]["DESIGN"]["dsr_by_N_G60"].items()))
    # the best configuration of each grid, deflated by the size of that grid (what a selection on DESIGN would be worth)
    print("\n=== had the best configuration of the grid been selected on DESIGN (deflated by the size of the grid)")
    out["best_of_grid"] = {}
    for name, gg in (("G60", g60), ("G240", g)):
        b = gg.loc[gg["sharpe_DESIGN"].idxmax()]
        x = series[(b.lookback, b.vm, b.step, b.trail)]
        m = moments(x)
        v_d = out["grid"][name]["var_annual"] / C.PPY
        sr0 = expected_max(len(gg), v_d)
        d = dict(sharpe_ann=m["sr"] * math.sqrt(C.PPY), sr0_ann=sr0 * math.sqrt(C.PPY), dsr=psr(m["sr"], m["n"], m["skew"], m["kurt"], sr0), n_trials=int(len(gg)))
        out["best_of_grid"][name] = d
        print(f"  {name}: best Sharpe {d['sharpe_ann']:.2f}, SR* {d['sr0_ann']:.2f} (N = {d['n_trials']}), DSR {d['dsr']:.4f}")
    try:                      # cross-check of the formulas with the helper of the other audit, when it is there
        import stat_tools as ST
        m = moments(C.split(dr, "DESIGN").values)
        v_d = out["grid"]["G240"]["var_annual"] / C.PPY
        a = ST.deflated_sharpe(m["sr"], m["n"], m["skew"], m["kurt"], N_WORST, v_d)["dsr"]
        print(f"\ncross-check with stat_tools.deflated_sharpe (DESIGN, N=250, G240): {a:.6f} vs {out['dsr']['DESIGN']['dsr_G240']:.6f}")
        out["crosscheck_stat_tools"] = [a, out["dsr"]["DESIGN"]["dsr_G240"]]
    except Exception as e:      # noqa: BLE001
        print("stat_tools cross-check skipped:", e)
    g.to_csv(C.os.path.join(C.HERE, "dynstat_04_grid.csv"), index=False)
    print("written:", C.save("dynstat_04_deflated_sharpe.json", out), "and dynstat_04_grid.csv")


if __name__ == "__main__":
    main()
