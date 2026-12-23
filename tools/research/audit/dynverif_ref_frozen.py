#!/usr/bin/env python3
"""
dynverif_ref_frozen.py -- gives the verifier's scripts the engine AS IT WAS AUDITED.

tools/research/oprdyn.py was rewritten by another session while this verification was running (around 01:57 UTC on
2026-12-23: previous close and sizing closes taken from every cash session, sigma with min_periods = lookback, a
maximum age for the windows).  The auditor's report describes the version before that change, md5
1088f23744c8ff199f77a7e11414eb3d (16620 bytes), which the verifier had recorded before the first and after the
last of its re-runs of the auditor's five scripts (so those re-runs used the audited version).

  dynverif_ref_engine_orig.py  byte-identical copy of that audited oprdyn.py (same md5)
  dynverif_ref_oprlib_orig.py  copy of oprlib.py, unchanged since 00:33 UTC (md5 a8855ee4d3126b15a88495f911fa4236)

Usage:  from dynverif_ref_frozen import L, Dn, IDX_DV
Nothing here reads data; the default data directory of the copied library does not exist (it would be
tools/data/idx), so a load without idx_dir fails instead of touching the holdout.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IDX_DV = os.path.join(ROOT, "data", "idx_dv")
assert IDX_DV.endswith(os.path.join("data", "idx_dv"))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

MD5_ENGINE = "1088f23744c8ff199f77a7e11414eb3d"
MD5_LIB = "a8855ee4d3126b15a88495f911fa4236"


def _md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


assert _md5(os.path.join(HERE, "dynverif_ref_engine_orig.py")) == MD5_ENGINE, "frozen engine copy altered"
assert _md5(os.path.join(HERE, "dynverif_ref_oprlib_orig.py")) == MD5_LIB, "frozen library copy altered"

import dynverif_ref_oprlib_orig as L          # noqa: E402

assert not os.path.isdir(L.IDX_DIR), "the copied library must not have a usable default data directory"
sys.modules["oprlib"] = L                      # the frozen engine does `import oprlib as L`
import dynverif_ref_engine_orig as Dn          # noqa: E402


def live_md5():
    """md5 of the live tools/research/oprdyn.py and oprlib.py (for the record)"""
    return (_md5(os.path.join(ROOT, "tools", "research", "oprdyn.py")), _md5(os.path.join(ROOT, "tools", "research", "oprlib.py")))


if __name__ == "__main__":
    e, l = live_md5()
    print(f"frozen engine md5 {MD5_ENGINE} | live oprdyn.py md5 {e} | identical: {e == MD5_ENGINE}")
    print(f"frozen library md5 {MD5_LIB} | live oprlib.py md5 {l} | identical: {l == MD5_LIB}")
