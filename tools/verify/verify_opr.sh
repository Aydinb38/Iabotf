#!/usr/bin/env bash
# Vérifie IABot_OPR : compilation stricte dans l'émulateur, tests du moteur de recherche, 22 scénarios,
# puis fidélité de l'EA au moteur de recherche sur tout l'historique (mêmes trades, à la minute et au prix près).
#   usage : tools/verify/verify_opr.sh      (données : tools/data/fetch_indices.sh US100 US500 US30)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BUILD="${BUILD_DIR:-$ROOT/build/opr}"      # BUILD_DIR=... pour compiler ailleurs
"$ROOT/tools/mql5emu/build.sh" "$ROOT/MQL5/Experts/IABot/IABot_OPR.mq5" "$BUILD"
rc=0
python3 -m pytest -q "$ROOT/tools/research/test_oprlib.py" "$ROOT/tools/research/test_oprdyn.py" || rc=1
python3 "$ROOT/tools/verify/run_opr_scenarios.py" "$BUILD" "$ROOT/data/m1" "$ROOT/tools/verify/last_report_opr.md" || rc=1
python3 "$ROOT/tools/verify/opr_parity.py" --emu "$BUILD/emu" --data "$ROOT/data/m1/US100_DUKA.csv" \
  --from 2013-01-01 --to 2026-12-31 || rc=1
exit $rc
