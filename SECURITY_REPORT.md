# Security Report

TaskForge is an offline command-line pipeline. It has no server, no authentication, no database and no
user input from the network. The relevant risks and how each is handled:

| Area | Status |
|---|---|
| Secrets | None used or required. No `.env`, no tokens, and no model API calls at runtime. |
| Dependencies | Generator: Python standard library only. Task containers: `click` (pinned commit) and `pytest`. |
| Supply chain | The base repository is pinned to a full 40-character commit and checked with `git rev-parse` in the Dockerfile and the pipeline. |
| Shell injection | Every subprocess call uses argument lists (`shell=False`). Patches are embedded in a quoted heredoc (`<<'TASKFORGE_PATCH'`), so the shell doesn't expand anything inside them. |
| Untrusted code | Tasks only run inside Harbor's Docker containers. The local gate runs click's own tests and the feature tests in throwaway git worktrees. |
| Grading integrity | `test.sh` restores click's `tests/` to the base commit before scoring (anti-tamper). Feature tests are hidden from the agent. Only `instruction.md` is visible. |
| Network in tests | No feature or regression test needs network access or credentials, as the participant guide requires. |
| Task content | All features are standard CLI functionality. None of them creates or exploits a vulnerability. |

Not done: a container image vulnerability scan (for example, Trivy on `python:3.12-slim`). No scanner was available in the build environment.
