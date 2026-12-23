"""Check 1c - daily cash-open and cash-close prices: Dukascopy (data/idx) against HistData (New York clock, see 1b).

For every session day present in both sources:
  open  = open of the bar stamped at the cash open (09:30 New York for the US indices)
  close = close of the last bar of the cash session (15:59 New York)
diff = Dukascopy - HistData, in index points and in basis points.  The level difference between two CFD feeds is the
basis of their pricing (cash index vs future +- fair value); it drifts with dividends and futures rolls, so a day is
judged against the median of its 11 neighbouring days: an isolated large residual is a bad print in one of the feeds.
The return of the first cash minute (close / open of the bar stamped at the open) is correlated with the HistData bars
stamped at open - 1, open and open + 1: the same stamp must give the best match.

run: python3 -I tools/research/audit/data_01c_daily_levels.py [SYMBOL ...]   (default: the six pairs)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402


def daily(sym):
    tz, op, cl = C.CASH[sym]
    d = C.load_idx(sym)
    h = C.load_histdata(C.HISTDATA[sym])
    h["ts"] = C.hist_to_utc(h.clock.values, "NY")
    h = h.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    C.add_local(h, tz)
    d = d[d.ts <= h.ts.max()]

    def pick(x, minute, col):
        return x[x["mod"] == minute].set_index("dnum")[col]

    out = pd.DataFrame({"d_open": pick(d, op, "o"), "h_open": pick(h, op, "o"), "d_close": pick(d, cl - 1, "c"),
                        "h_close": pick(h, cl - 1, "c"), "d_c0": pick(d, op, "c"), "h_c0": pick(h, op, "c"),
                        "h_om1": pick(h, op - 1, "o"), "h_cm1": pick(h, op - 1, "c"), "h_op1": pick(h, op + 1, "o"),
                        "h_cp1": pick(h, op + 1, "c")})
    out = out.dropna(subset=["d_open", "h_open"])
    out["date"] = out.index.values.astype("datetime64[D]")
    out["year"] = out["date"].values.astype("datetime64[Y]").astype(int) + 1970
    for k in ("open", "close"):
        out[f"diff_{k}"] = out[f"d_{k}"] - out[f"h_{k}"]
        out[f"bps_{k}"] = out[f"diff_{k}"] / out[f"h_{k}"] * 1e4
        # the basis between the two feeds drifts (dividends, futures rolls): judge a day against its neighbours
        out[f"res_{k}"] = out[f"bps_{k}"] - out[f"bps_{k}"].rolling(11, center=True, min_periods=5).median()
    return out


def summarise(sym, t):
    rows, outl = [], []
    for y, g in t.groupby("year"):
        row = dict(symbol=sym, year=int(y), days=len(g))
        for k in ("open", "close"):
            x = g[f"bps_{k}"].dropna(); r = g[f"res_{k}"].dropna()
            mad = r.abs().median()
            lim = max(10 * mad, 10.0)
            row.update({f"{k}_med_pts": round(g[f"diff_{k}"].median(), 2), f"{k}_med_bps": round(x.median(), 2),
                        f"{k}_p01_bps": round(x.quantile(0.01), 1), f"{k}_p99_bps": round(x.quantile(0.99), 1),
                        f"{k}_resid_mad_bps": round(mad, 2), f"{k}_outliers": int((r.abs() > lim).sum())})
            for _, q in g[g[f"res_{k}"].abs() > lim].iterrows():
                outl.append(dict(symbol=sym, date=str(q["date"])[:10], what=k, duka=q[f"d_{k}"], hist=q[f"h_{k}"],
                                 diff_bps=round(q[f"bps_{k}"], 1), vs_neighbours_bps=round(q[f"res_{k}"], 1)))
        # return of the first cash minute: Dukascopy bar stamped at the open against the HistData bars stamped at
        # open - 1, open, open + 1
        rd = np.log(g.d_c0 / g.d_open)
        for name, o, c in (("m1", "h_om1", "h_cm1"), ("same", "h_open", "h_c0"), ("p1", "h_op1", "h_cp1")):
            rh = np.log(g[c] / g[o])
            v = rd.notna() & rh.notna()
            row[f"firstbar_corr_{name}"] = round(float(np.corrcoef(rd[v], rh[v])[0, 1]), 3) if v.sum() > 20 else np.nan
        rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(outl)


if __name__ == "__main__":
    syms = sys.argv[1:] or list(C.HISTDATA)
    pd.set_option("display.width", 280); pd.set_option("display.max_rows", 2000); pd.set_option("display.max_columns", 60)
    for s in syms:
        t = daily(s)
        summ, outl = summarise(s, t)
        C.write(f"01c_daily_{s}.csv", t.to_csv())
        print(f"\n=== {s} vs HistData {C.HISTDATA[s].upper()}: {len(t)} common session days   (diff = Dukascopy - HistData)")
        print(summ.to_string(index=False))
        ok = (summ.firstbar_corr_same >= summ.firstbar_corr_m1) & (summ.firstbar_corr_same >= summ.firstbar_corr_p1)
        print(f"    first cash minute: the HistData bar with the SAME stamp is the best match in {int(ok.sum())}/{len(summ)} years")
        if len(outl):
            print(f"    isolated outliers (|diff - median of the 11 neighbouring days| > max(10 MAD, 10 bps)): {len(outl)}")
            print(outl.to_string(index=False))
