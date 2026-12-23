#!/usr/bin/env bash
# Compile les deux EA dans l'émulateur (contrôles stricts) puis exécute les 18 scénarios de chacun.
#   usage : tools/verify/verify_all.sh      (données dans data/m1, voir tools/data/fetch_data.sh)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
"$ROOT/tools/mql5emu/build.sh" "$ROOT/MQL5/Experts/IABot/IABot_EURUSD.mq5" "$ROOT/build/eurusd"
"$ROOT/tools/mql5emu/build.sh" "$ROOT/MQL5/Experts/IABot/IABot_FX_M5.mq5" "$ROOT/build/fx"
"$ROOT/tools/mql5emu/build.sh" "$ROOT/MQL5/Experts/IABot/IABot_M5.mq5" "$ROOT/build/gold"
rc=0
python3 "$ROOT/tools/verify/run_scenarios.py" "$ROOT/build/eurusd" "$ROOT/data/m1" "$ROOT/tools/verify/last_report_eurusd.md" eurusd || rc=1
python3 "$ROOT/tools/verify/run_scenarios.py" "$ROOT/build/fx" "$ROOT/data/m1" "$ROOT/tools/verify/last_report_fx.md" fx || rc=1
python3 "$ROOT/tools/verify/run_scenarios.py" "$ROOT/build/gold" "$ROOT/data/m1" "$ROOT/tools/verify/last_report.md" gold || rc=1
# robot OPR sur indice (seulement si ses données sont là : tools/data/fetch_indices.sh US100 US500 US30)
if [ -f "$ROOT/data/m1/US100_DUKA.csv" ]; then "$ROOT/tools/verify/verify_opr.sh" || rc=1; fi
exit $rc
