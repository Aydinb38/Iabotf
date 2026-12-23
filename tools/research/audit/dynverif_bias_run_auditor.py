"""Re-runs one of the auditor's scripts, UNMODIFIED, against a chosen state of the engine.

usage: dynverif_bias_run_auditor.py <orig|cur> <auditor script> [arguments of the script ...]

  orig : `import oprlib` / `import oprdyn` return the saved copies of the files the auditor audited
         (dynverif_bias_oprlib_orig.py, dynverif_bias_engine_orig.py);
  cur  : the files tools/research/oprlib.py and tools/research/oprdyn.py as they are on disk now.

The first line printed identifies the code that ran (sha256 of the files).
"""
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dynverif_bias_common as V


def main():
    which, script = sys.argv[1], sys.argv[2]
    assert which in ("orig", "cur")
    path = script if os.path.isabs(script) else os.path.join(V.AUD, script)
    assert os.path.basename(path).startswith("dynbias_"), "this wrapper only runs the auditor's dynbias_ scripts"
    print("### " + V.stamp(which))
    if which == "orig":
        V.install_as_live("orig")
    sys.argv = [path] + sys.argv[3:]
    sys.stdout.flush()
    runpy.run_path(path, run_name="__main__")
    print("### end | " + V.stamp(which))


if __name__ == "__main__":
    main()
