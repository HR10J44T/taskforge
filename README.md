# TaskForge: a verified feature-task factory for pallets/click

**Innodata Frontier AI Hackathon 2026, Track 1 (Coding Task Factory)**

TaskForge turns a pinned, unmodified commit of [pallets/click](https://github.com/pallets/click) into
Harbor 0.25.x task packages for evaluating AI coding agents on **feature development** (no bug-fix tasks).
Each task is written once as a spec. The pipeline turns it into a Harbor package and ships it only
if it passes a validation gate.

| | |
|---|---|
| Target repo | `pallets/click` |
| Base | tag `8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (2,459 tests collected, all green) |
| Tasks generated | 5 |
| Local gate result | 5/5 pass (see `evidence/summary.json`) |

**Live report:** https://hr10j44t.github.io/taskforge/ (built from `tasks/` and `evidence/` by `scripts/build_site.py`)

## Quick start

```bash
git clone <this repo> && cd taskforge
./scripts/run_all.sh                 # clone click@8.5.1, generate 5 tasks, run the local gate
./scripts/harbor_validate.sh         # official Harbor nop/oracle matrix (needs Docker + harbor==0.25.*)
```

Requirements: Python 3.10+, git and pytest. Harbor and Docker are only needed for `harbor_validate.sh`.
The generator itself uses only the Python standard library.

## What makes it different

1. **Decoy mutation gate.** Every spec includes a *decoy*: a realistic but wrong implementation
   (for example, KB treated as 1024 bytes, or error positions off by one). A task only ships if its tests
   **reject** the decoy. This shows the tests check behaviour and don't just check that a symbol exists.
2. **The local gate and Harbor use the same reward code.** `tests/reward.py` runs inside the container
   and is also imported by the local validator. Both apply the spec rule: any regression failure gives 0.0,
   otherwise the reward is the share of feature tests that pass.
3. **Anti-tamper verifier.** `test.sh` restores click's `tests/` folder to the base commit before scoring,
   so an agent can't pass the regression checks by editing or deleting existing tests.
4. **Patches come from real `git diff` output.** Reference and decoy code is applied in throwaway
   `git worktree`s at the base commit. Edits use anchors that must match exactly once, so a spec fails
   loudly if the upstream code drifts.
5. **Pinned and reproducible.** The pipeline refuses to run unless HEAD equals the pinned commit and the
   working tree is clean. CI regenerates the tasks and fails if they differ from the committed ones.

## Validation matrix

| Variant | What it is | Expected | Observed (local gate) |
|---|---|---|---|
| nop | untouched base commit | reward 0.0, regressions green | 0.0 on all 5 |
| oracle | reference patch | 1.0 | 1.0 on all 5 |
| decoy | plausible wrong patch | < 1.0 | 0.67 / 0.82 / 0.88 / 0.86 / 0.75 |

Per-task evidence, including counts, timings and the decoy patch, is in `evidence/<task>/validation.json`.

> **Honesty note:** the table above comes from the local gate. It runs pytest outside Docker using the
> same reward code. The official `harbor run` nop/oracle commands are scripted in
> `scripts/harbor_validate.sh` but were **not executed during development**, because Docker and Harbor
> were not available in the build environment. Check the `task.toml` keys against your Harbor 0.25.x
> install before relying on them.

## The five tasks (different behaviour, rules and interactions)

| Task | Kind of behaviour | Decoy rejected |
|---|---|---|
| `click-bytesize-param-type` | unit parsing, decimal vs binary, bounds | KB = 1024 |
| `click-duration-param-type` | compound grammar with ordering and uniqueness rules | order rule not enforced |
| `click-keyvalue-param-type` | composition with any `type=`, `multiple=True` → dict | split on last `=` |
| `click-delimited-param-type` | per-item conversion with positional error reporting | 0-based positions |
| `click-result-check-returncode` | testing-API change in `click.testing.Result` | ignores plain non-zero exits |

## Task package layout (Harbor)

```
tasks/<id>/
  instruction.md            # only file the agent sees
  task.toml                 # metadata incl. base_commit (40 chars), repo, license
  environment/Dockerfile    # python:3.12-slim, clone click, checkout base_commit, pip install -e .
  solution/solve.sh         # oracle: git apply of the embedded reference patch
  solution/solution.patch
  tests/test.sh             # verifier -> /logs/verifier/reward.txt
  tests/test_feature.py     # hidden feature tests
  tests/fail_to_pass.json   # feature test ids
  tests/pass_to_pass.json   # 2,459 regression ids from click's own suite
  tests/reward.py           # shared reward rule
```

## Architecture

```
specs.py ──► pipeline.py ──┬─► git worktree @base ─► apply reference ─► git diff ─► solution/
  (instruction,            ├─► git worktree @base ─► apply decoy ─────► git diff ─► evidence/
   reference, decoy,       ├─► collect ids ─► fail_to_pass.json / pass_to_pass.json
   tests)                  ├─► render templates ─► task.toml, Dockerfile, test.sh, solve.sh
                           └─► gate: nop / oracle / decoy ─► reward.py ─► evidence/*.json
```

## Adding a task

Add a dict to `SPECS` in `taskforge/specs.py` with `instruction`, `reference`, `decoy` and `tests`,
then run `./scripts/run_all.sh`. If the gate fails, the task is reported and the run exits non-zero.

## Assumptions and limits

- The specs are written by the authors with help from an AI coding assistant (Claude). The pipeline
  automates patching, packaging, id collection and validation. It does not generate specs with an LLM.
- New features were checked not to exist in click 8.5.1. Each was confirmed by grepping the source
  for the new names.
- Skipped and xfail regression tests count as non-failures, because some click tests are
  platform-dependent.

## Documentation

- [docs/TECHNICAL.md](docs/TECHNICAL.md): design decisions, assumptions, variation strategy, limitations
- [TEST_REPORT.md](TEST_REPORT.md): every test run and its result
- [SECURITY_REPORT.md](SECURITY_REPORT.md): threat surface and mitigations

## Tools and models used

Python, pytest, git, Docker and Harbor. Claude (Anthropic) was used as a coding assistant to write
the pipeline and task specs.

License: MIT (pipeline). Generated patches target click, which is BSD-3-Clause.
