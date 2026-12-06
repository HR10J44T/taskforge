# Test Report

Everything below was produced by commands that were actually executed. Nothing in this report is estimated.

## Environment
- Python 3.13, pytest (system), git 2.43, Linux. No Docker or Harbor was available, so this is the local gate only.
- Target: pallets/click `8.5.1` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`

## 1. Baseline suite at the base commit
`PYTHONPATH=src python -m pytest -q tests` → **2434 passed, 24 skipped, 1 xfailed, 0 failed** (2,459 collected).

## 2. Validation gate (`python -m taskforge.pipeline --validate`)
Each cell is the reward computed by `tests/reward.py`. The regression suite runs in full (2,459 tests) for every variant.

| Task | Feature tests | nop | oracle | decoy (feature passed) | Gate |
|---|---|---|---|---|---|
| `click-bytesize-param-type` | 18 | 0.0 (0 reg. fail) | 1.0 (0 reg. fail) | 0.6667 (12/18) | PASS |
| `click-delimited-param-type` | 7 | 0.0 (0 reg. fail) | 1.0 (0 reg. fail) | 0.8571 (6/7) | PASS |
| `click-duration-param-type` | 17 | 0.0 (0 reg. fail) | 1.0 (0 reg. fail) | 0.8235 (14/17) | PASS |
| `click-keyvalue-param-type` | 8 | 0.0 (0 reg. fail) | 1.0 (0 reg. fail) | 0.875 (7/8) | PASS |
| `click-result-check-returncode` | 4 | 0.0 (0 reg. fail) | 1.0 (0 reg. fail) | 0.75 (3/4) | PASS |
All 5 decoys were rejected: none reached reward 1.0. Per-task JSON is in `evidence/<task>/validation.json`.

## 3. Oracle script check
Each `solution/solve.sh` was run against a clean checkout of the base commit (with `/app` replaced by the local path).
All 5 applied cleanly, and the checkout was reset after each one.

## 4. Fresh-clone reproducibility
The repository was cloned again into a new directory and `./scripts/run_all.sh` was run from scratch. That clones click, generates the tasks and runs the gate.
The results are recorded in section 6.

## 5. Not executed
- `harbor run -a nop` / `-a oracle` in Docker (see `scripts/harbor_validate.sh`). The Harbor CLI and Docker were not available while this was built.
- The GitHub Actions workflow has not run yet; it first runs after the repository is pushed.

## 6. Fresh-clone run result
`git clone` → `./scripts/run_all.sh` in a new directory: **exit 0**, all 5 gates PASS with the same rewards as above.
The regenerated `tasks/` folder was **byte-identical** to the committed one (`git status --porcelain tasks` → 0 changes). Generation is deterministic.
