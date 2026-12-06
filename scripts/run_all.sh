#!/bin/bash
# One command: clone click at the pinned commit, generate all tasks, run the local 4-way gate.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -d .work/click ]; then
  git clone https://github.com/pallets/click.git .work/click
fi
git -C .work/click checkout --detach 8.5.1
test "$(git -C .work/click rev-parse HEAD)" = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
python3 -m pip install -q pytest
python3 -m taskforge.pipeline --repo .work/click --out tasks --evidence evidence --validate
