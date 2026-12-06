#!/bin/bash
# Verifier. Reward rule (same code as the local validator, tests/reward.py):
#   any pass_to_pass regression test fails -> 0.0
#   else reward = share of fail_to_pass feature tests that pass
set -uo pipefail
mkdir -p /logs/verifier
cd /app

# Anti-tamper: restore click's own test suite to the base commit so an agent
# cannot "pass" regressions by editing or deleting existing tests.
git checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 -- tests 2>/dev/null || true

python -m pytest -q -p no:cacheprovider tests --junitxml=/logs/verifier/regression.xml \
    > /logs/verifier/regression.log 2>&1

mkdir -p /tmp/feature && cp /tests/test_feature.py /tmp/feature/
(cd /tmp/feature && python -m pytest -q -p no:cacheprovider test_feature.py \
    --junitxml=/logs/verifier/feature.xml > /logs/verifier/feature.log 2>&1)

python /tests/reward.py /logs/verifier/regression.xml /logs/verifier/feature.xml \
    /tests/fail_to_pass.json /tests/pass_to_pass.json /logs/verifier/reward.txt \
    || echo 0 > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
