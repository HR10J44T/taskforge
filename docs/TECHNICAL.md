# Technical Explanation

## 1. Goal and scope

Track 1 asks for an automated factory that produces realistic **feature-development** tasks from one of
three starter repositories, packaged for Harbor 0.25.x. TaskForge targets **pallets/click**. Each task
starts from an unmodified upstream commit where the whole test suite passes. Every generated feature is
new: none of the added names (`ByteSize`, `Duration`, `KeyValue`, `Delimited`,
`Result.check_returncode`) exist in click 8.5.1.

## 2. Base commit

| Field | Value |
|---|---|
| Repository | https://github.com/pallets/click |
| Tag | `8.5.1` (latest release at build time) |
| Commit | `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` |
| Baseline suite | 2,459 tests collected: 2,434 passed, 24 skipped, 1 xfailed, 0 failed |

The commit is recorded in every `task.toml` as `base_commit`. The Dockerfile checks out that exact
commit and checks it with `git rev-parse HEAD`.

## 3. Design decisions

**Spec-driven generation.** Each task is described in one place (`taskforge/specs.py`) as:
requirements, a reference implementation, a decoy implementation and feature tests. The pipeline
derives everything else from the spec: patches, test ids, the Harbor files and the evidence. Because
of this, a new task adds new behaviour, not new packaging work.

**Real patches, not hand-written diffs.** Edits are applied inside a `git worktree` created at the base
commit, and the patch is the output of `git diff`. Edits use anchors that must match exactly once. If
upstream code changes so that an anchor is missing or appears more than once, the pipeline stops with
an error instead of producing a broken patch.

**Test ids from collection.** `pass_to_pass.json` is the result of `pytest --collect-only` at the base
commit. `fail_to_pass.json` is collected with the reference patch applied, because the feature tests
can't import on the baseline. Ids are sorted, so the output is deterministic.

**One reward implementation.** `tests/reward.py` uses only the standard library. It reads JUnit XML
from the regression run and the feature run, then applies the rule from the participant guide:

- If any regression test fails or goes missing, the reward is 0.0.
- Otherwise, the reward is the share of feature tests that pass.
- Skipped and xfail tests count as non-failures.

The in-container verifier (`test.sh`) and the local validator call the same function.

**Anti-tamper.** Before scoring, `test.sh` runs `git checkout <base_commit> -- tests`. An agent that
weakens or deletes click's existing tests therefore can't avoid the regression check.

**Feature tests run outside the repo tree.** They are copied to `/tmp/feature`, so click's `conftest.py`
and pytest configuration don't affect them. They create their own `CliRunner`.

## 4. Validation gate

For every task the pipeline runs three variants against fresh worktrees and scores them with `reward.py`:

| Variant | Expected |
|---|---|
| nop (base commit) | reward 0.0 and 0 regression failures |
| oracle (reference patch) | reward 1.0 |
| decoy (plausible wrong patch) | reward < 1.0 |

A task that fails any check makes the run exit with a non-zero code. The decoy is a mutation test aimed
at the most likely real-world mistake for that feature. It checks that the hidden tests specify
behaviour and don't just test that a symbol exists.

## 5. Task variation strategy

The five tasks differ in which part of click they touch, the kind of rule they enforce and how they
interact with other parts of click:

| Task | Area | Rule type | Interaction |
|---|---|---|---|
| ByteSize | `types.py` | numeric/unit semantics + bounds | standalone type, int passthrough |
| Duration | `types.py` | grammar with ordering/uniqueness constraints | returns `timedelta` |
| KeyValue | `types.py` | splitting semantics | composes with any `type=`, `multiple=True` |
| Delimited | `types.py` | per-item conversion | wraps inner type, error message rewriting |
| check_returncode | `testing.py` | assertion API | `CliRunner`/`Result`, exceptions vs exit codes |

## 6. Assumptions

- Harbor mounts the task's `tests/` folder at `/tests` and reads the reward from
  `/logs/verifier/reward.txt`. The working directory in the container is `/app`.
- Harbor runs `solution/solve.sh` for the oracle agent. The patch is embedded in `solve.sh`, so it
  doesn't depend on where the solution folder is mounted.
- The `task.toml` field names follow the Harbor 0.25.x task format as we understand it. They have not
  been checked by running `harbor`. See the limitations below.

## 7. Limitations (stated honestly)

- **Harbor/Docker runs were not executed during development.** The nop and oracle commands are
  scripted in `scripts/harbor_validate.sh`. The reported numbers come from the local gate, which uses
  the same reward code but runs pytest outside Docker.
- Specs are written by people. The pipeline automates everything after the spec. It does not generate
  specs with an LLM.
- Each task has one decoy. Using several decoys per task would give a finer measure of test strength.

## 8. Reused components

- pallets/click (BSD-3-Clause): the target repository. It is not vendored; it is cloned at build time.
- pytest: runs the tests and writes JUnit XML.
- Harbor 0.25.x: the task format and runner.

## 9. Tools and models declared

The participant guide asks teams to declare all tools and models they used:

- Python 3, pytest, git, Docker, Harbor.
- An AI coding assistant, Anthropic's Claude, helped write the pipeline code, task specs and
  documentation. All results in this repository come from commands that were actually run.
- No model API is called at runtime. The pipeline is deterministic.
