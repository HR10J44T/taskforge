#!/bin/bash
# Run the official Harbor validation matrix (requires Docker + harbor==0.25.*).
#   nop    -> expected reward 0.0
#   oracle -> expected reward 1.0
set -euo pipefail
OUT=${1:-harbor-runs}
for t in tasks/*/; do
  name=$(basename "$t")
  for agent in nop oracle; do
    echo "== $name / $agent"
    harbor run -p "$t" -a "$agent" -k 1 -o "$OUT/$name-$agent" --no-delete -y | tee "$OUT-$name-$agent.log"
  done
done
