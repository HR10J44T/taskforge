#!/bin/bash
# Oracle: apply the reference implementation (identical to solution/solution.patch).
set -euo pipefail
cd /app
git apply --verbose <<'TASKFORGE_PATCH'
{{patch}}TASKFORGE_PATCH
