#!/bin/bash
# Run both EMTAD stages on the scenario files.
#   bash run_all.sh                  all scenarios in scenarios/
#   bash run_all.sh InputA0 InputA1  selected scenarios
# Outputs go to output/: pso_<scenario>.json and plot_<scenario>.png (stage 1),
# pso_results_<scenario>.json and pso_results_visualization_<scenario>.png (stage 2).
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/output"
cd "$ROOT/output"
if [ $# -gt 0 ]; then NAMES="$@"; else NAMES=$(cd "$ROOT/scenarios" && ls Input*.json | sed 's/\.json$//'); fi
for n in $NAMES; do
  cp "$ROOT/scenarios/$n.json" .
  echo "== $n: stage 1 (coverage-sphere intersection)"
  python3 "$ROOT/dynamicps.py" "$n.json" > "log_$n.txt"
  if [ -s "pso_$n.json" ] && [ "$(cat pso_$n.json)" != "{}" ]; then
    echo "== $n: stage 2 (particle search for the UAV positions)"
    python3 "$ROOT/pso.py" "$n.json" "pso_$n.json" >> "log_$n.txt"
  else
    echo "   no candidate area found; see log_$n.txt"
  fi
done
