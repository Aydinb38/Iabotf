"""Verifier helper: re-runs one of the auditor's dynstat_* scripts WITHOUT touching the files it wrote.

The dynstat scripts save their JSON / CSV next to themselves (dynstat_common.HERE).  Re-running them as they are would
overwrite existing files, which the verification rules forbid; here HERE is redirected to an output directory first, so
the fresh results can be compared with the auditor's originals.

    python3 tools/research/audit/dynverif_stats_rerun.py <out_dir> dynstat_03_concentration.py [script args]
"""
import os
import runpy
import sys

AUDIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AUDIT)

import dynstat_common as C  # noqa: E402

out_dir, script = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
assert os.path.abspath(out_dir) != AUDIT
C.HERE = os.path.abspath(out_dir)                    # save() and the grid CSV go there
assert os.path.basename(C.IDX_DV) == "idx_dv"        # the data directory is not derived from HERE
sys.argv = [os.path.join(AUDIT, script)] + sys.argv[3:]
runpy.run_path(os.path.join(AUDIT, script), run_name="__main__")
