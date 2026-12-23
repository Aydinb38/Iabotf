"""Check 0 - the local-time conversion.

Compares three independent conversions of the UTC timestamps of every parquet file to exchange local time:
  (1) the legal daylight-saving rules coded in data_common (no tz database),
  (2) pandas tz_convert (what oprlib.Data does),
  (3) oprlib.Data itself (mod / days), imported read-only.
Any mismatch is printed; exit code 1 if there is one.
run: python3 -I tools/research/audit/data_00_timeconv.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import data_common as C  # noqa: E402
import oprlib as L  # noqa: E402

bad = 0
for sym in C.SYMBOLS:
    tz, op, cl = C.CASH[sym]
    assert L.SPEC[sym] == (tz, op, cl), (sym, L.SPEC[sym])
    df = C.load_idx(sym)
    ts = df.ts.values
    loc = pd.to_datetime(ts, unit="s", utc=True).tz_convert(tz)
    mod2 = (loc.hour * 60 + loc.minute).values
    day2 = loc.tz_localize(None).normalize().values.astype("datetime64[D]")
    n1 = int((mod2 != df["mod"].values).sum()); n2 = int((day2 != df["day"].values).sum())
    d = L.Data(sym, df[["ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol"]], tz, op, cl)
    n3 = int((d.mod != df["mod"].values).sum()); n4 = int((d.bar_day != df["day"].values).sum())
    mono = int((np.diff(ts) <= 0).sum()); on_min = int((ts % 60 != 0).sum())
    print(f"{sym:7s} rows {len(df):8d}  rules-vs-pandas: mod {n1} day {n2}   rules-vs-oprlib.Data: mod {n3} day {n4}   "
          f"non-increasing ts {mono}   ts not on a minute {on_min}   days {len(d.days)}")
    bad += n1 + n2 + n3 + n4 + mono + on_min
print("RESULT:", "OK - identical conversions, strictly increasing minute timestamps" if bad == 0 else f"MISMATCH ({bad})")
sys.exit(1 if bad else 0)
