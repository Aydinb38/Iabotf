"""The scenarios of tools/research/test_oprlib.py replayed through the independent reference (ref_sim.run_ref).

Every test function of test_oprlib is called with `L.run` replaced by a proxy that
  1. runs oprlib.run and ref_sim.run_ref on the same synthetic Data and parameters,
  2. asserts that both give the same trades (direction, minutes, fill, D, R, reason),
  3. returns the REFERENCE trades, so the hand-computed assertions of the unit tests are checked against the reference.

run: python3 -m pytest tools/research/audit/ref_test_unit_scenarios.py -q
"""
import os
import sys

import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402
import ref_sim as RS  # noqa: E402
import test_oprlib as T  # noqa: E402

CALLS = []


class Proxy:
    """Stands for the oprlib module inside test_oprlib: everything is forwarded except run()."""

    def __getattr__(self, name):
        return getattr(L, name)

    @staticmethod
    def run(data, days_mask=None, **kw):
        lib = L.run(data, days_mask, **kw)
        ref = RS.run_ref(data, days_mask=days_mask, **kw)
        CALLS.append(kw)
        assert len(lib) == len(ref), (kw, lib, ref)
        for a, b in zip(lib.itertuples(index=False), ref):
            assert (a.dir, a.entry_min, a.exit_min, a.reason, a.entry_ts, a.exit_ts) == \
                   (b["dir"], b["entry_min"], b["exit_min"], b["reason"], b["entry_ts"], b["exit_ts"]), (kw, a, b)
            assert a.fill == pytest.approx(b["fill"], abs=1e-9) and a.D == pytest.approx(b["D"], abs=1e-9)
            assert a.R == pytest.approx(b["R"], abs=1e-9), (kw, a, b)
        out = pd.DataFrame({
            "date": data.days[[t["day_idx"] for t in ref]].astype("datetime64[ns]"),
            "dir": [t["dir"] for t in ref], "entry_min": [t["entry_min"] for t in ref],
            "exit_min": [t["exit_min"] for t in ref], "fill": [t["fill"] for t in ref], "D": [t["D"] for t in ref],
            "R": [t["R"] for t in ref], "reason": [t["reason"] for t in ref],
        })
        return out


SCENARIOS = sorted(n for n in dir(T) if n.startswith("test_"))


def test_all_fourteen_scenarios_are_collected():
    assert len(SCENARIOS) == 14, SCENARIOS


@pytest.mark.parametrize("name", SCENARIOS)
def test_scenario_through_reference(name, monkeypatch):
    monkeypatch.setattr(T, "L", Proxy())
    before = len(CALLS)
    getattr(T, name)()
    if name not in ("test_stats_and_equity",):
        assert len(CALLS) > before, "the scenario did not go through run()"
