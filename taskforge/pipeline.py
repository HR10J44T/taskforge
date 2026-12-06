"""TaskForge pipeline: spec -> verified Harbor task package.

Usage:
    python -m taskforge.pipeline --repo /path/to/click --out tasks [--validate]

Stages per task:
  1. Verify the clone is clean and at the pinned base commit.
  2. Materialise the reference and decoy implementations in throwaway git
     worktrees and capture them as real `git diff` patches.
  3. Emit the Harbor package (instruction.md, task.toml, environment/,
     solution/, tests/ incl. fail_to_pass.json / pass_to_pass.json).
  4. (--validate) Run the 4-way gate locally, using the exact reward rule the
     task's tests/test.sh uses:
        nop     -> reward 0.0   (feature tests fail, regressions pass)
        oracle  -> reward 1.0   (everything passes)
        decoy   -> reward < 1.0 (tests reject a plausible wrong implementation)
        regress -> baseline suite green at base commit
     Results are written to evidence/<task>/validation.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .reward import compute_reward
from .specs import SPECS

REPO_URL = "https://github.com/pallets/click.git"
BASE_TAG = "8.5.1"
BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
TEMPLATES = Path(__file__).parent / "templates"


def sh(cmd, cwd=None, check=True, env=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))} failed:\n{p.stdout}\n{p.stderr}")
    return p


def check_repo(repo: Path):
    head = sh(["git", "rev-parse", "HEAD"], cwd=repo).stdout.strip()
    if head != BASE_COMMIT:
        raise SystemExit(f"repo HEAD {head} != pinned base commit {BASE_COMMIT}; run: git checkout {BASE_TAG}")
    if sh(["git", "status", "--porcelain"], cwd=repo).stdout.strip():
        raise SystemExit("repo has local modifications; tasks must start from an unmodified commit")


def apply_edits(root: Path, edits):
    for path, anchor, text, mode in edits:
        f = root / path
        src = f.read_text()
        if mode == "append":
            src = src.rstrip("\n") + "\n" + text
        elif mode == "after":
            n = src.count(anchor)
            if n != 1:
                raise RuntimeError(f"anchor in {path} matched {n} times (need exactly 1)")
            src = src.replace(anchor, anchor + text)
        else:
            raise ValueError(mode)
        f.write_text(src)


def make_patch(repo: Path, edits) -> str:
    wt = Path(tempfile.mkdtemp(prefix="tf-wt-"))
    shutil.rmtree(wt)
    sh(["git", "worktree", "add", "--detach", str(wt), BASE_COMMIT], cwd=repo)
    try:
        apply_edits(wt, edits)
        return sh(["git", "diff"], cwd=wt).stdout
    finally:
        sh(["git", "worktree", "remove", "--force", str(wt)], cwd=repo)


def collect_regression_ids(repo: Path) -> list[str]:
    p = sh([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests"],
           cwd=repo, check=False, env=_env(repo))
    return sorted(l.strip() for l in p.stdout.splitlines() if "::" in l)


def feature_ids(test_file: Path, repo: Path) -> list[str]:
    """Feature test ids are collected against the oracle (they can't import on baseline)."""
    p = sh([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(test_file)],
           cwd=test_file.parent, check=False, env=_env(repo))
    return sorted(l.strip().split("::", 1)[1] for l in p.stdout.splitlines() if "::" in l)


def _env(repo: Path):
    import os
    e = dict(os.environ)
    e["PYTHONPATH"] = str(repo / "src")
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def render(name: str, **kw) -> str:
    out = (TEMPLATES / name).read_text()
    for k, v in kw.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


def emit_task(spec, repo: Path, out: Path, regression_ids):
    tdir = out / spec["id"]
    if tdir.exists():
        shutil.rmtree(tdir)
    (tdir / "environment").mkdir(parents=True)
    (tdir / "solution").mkdir()
    (tdir / "tests").mkdir()

    ref_patch = make_patch(repo, spec["reference"])
    decoy_patch = make_patch(repo, spec["decoy"])

    (tdir / "instruction.md").write_text(spec["instruction"])
    (tdir / "task.toml").write_text(render(
        "task.toml", id=spec["id"], title=spec["title"], difficulty=spec["difficulty"],
        tags=json.dumps(spec["tags"]), base_commit=BASE_COMMIT, base_tag=BASE_TAG, repo_url=REPO_URL))
    (tdir / "environment" / "Dockerfile").write_text(render("Dockerfile", base_commit=BASE_COMMIT, repo_url=REPO_URL))
    (tdir / "solution" / "solution.patch").write_text(ref_patch)
    (tdir / "solution" / "solve.sh").write_text(render("solve.sh", patch=ref_patch))
    (tdir / "solution" / "solve.sh").chmod(0o755)
    test_file = tdir / "tests" / "test_feature.py"
    test_file.write_text(spec["tests"])
    (tdir / "tests" / "test.sh").write_text(render("test.sh", base_commit=BASE_COMMIT))
    (tdir / "tests" / "test.sh").chmod(0o755)
    shutil.copy(Path(__file__).parent / "reward.py", tdir / "tests" / "reward.py")
    (tdir / "tests" / "pass_to_pass.json").write_text(json.dumps(regression_ids, indent=0))
    return tdir, ref_patch, decoy_patch


def run_variant(repo: Path, tdir: Path, patch: str | None, workdir: Path) -> dict:
    """Mirror tests/test.sh outside Docker: apply patch, run regression + feature tests, score."""
    wt = workdir / "wt"
    sh(["git", "worktree", "add", "--detach", str(wt), BASE_COMMIT], cwd=repo)
    try:
        if patch:
            pf = workdir / "p.patch"
            pf.write_text(patch)
            sh(["git", "apply", str(pf)], cwd=wt)
        env = _env(wt)
        t0 = time.time()
        sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests",
            f"--junitxml={workdir/'regression.xml'}"], cwd=wt, check=False, env=env)
        feat = workdir / "feature"
        feat.mkdir(exist_ok=True)
        shutil.copy(tdir / "tests" / "test_feature.py", feat / "test_feature.py")
        sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(feat / "test_feature.py"),
            f"--junitxml={workdir/'feature.xml'}"], cwd=feat, check=False, env=env)
        res = compute_reward(
            workdir / "regression.xml", workdir / "feature.xml",
            json.loads((tdir / "tests" / "fail_to_pass.json").read_text()),
            json.loads((tdir / "tests" / "pass_to_pass.json").read_text()),
        )
        res["seconds"] = round(time.time() - t0, 2)
        return res
    finally:
        sh(["git", "worktree", "remove", "--force", str(wt)], cwd=repo)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=Path)
    ap.add_argument("--out", default=Path("tasks"), type=Path)
    ap.add_argument("--evidence", default=Path("evidence"), type=Path)
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--only", help="comma-separated task ids")
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    check_repo(repo)
    regression_ids = collect_regression_ids(repo)
    print(f"[taskforge] base {BASE_TAG} {BASE_COMMIT}: {len(regression_ids)} regression tests collected")

    summary = []
    specs = [s for s in SPECS if not a.only or s["id"] in a.only.split(",")]
    for spec in specs:
        tdir, ref_patch, decoy_patch = emit_task(spec, repo, a.out, regression_ids)
        # fail_to_pass ids are collected against the oracle implementation
        with tempfile.TemporaryDirectory() as tmp:
            wt = Path(tmp) / "wt"
            sh(["git", "worktree", "add", "--detach", str(wt), BASE_COMMIT], cwd=repo)
            try:
                (Path(tmp) / "p.patch").write_text(ref_patch)
                sh(["git", "apply", str(Path(tmp) / "p.patch")], cwd=wt)
                shutil.copy(tdir / "tests" / "test_feature.py", Path(tmp) / "test_feature.py")
                f2p = feature_ids(Path(tmp) / "test_feature.py", wt)
            finally:
                sh(["git", "worktree", "remove", "--force", str(wt)], cwd=repo)
        (tdir / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1))
        print(f"[taskforge] emitted {tdir} ({len(f2p)} feature tests)")

        if a.validate:
            ev = a.evidence / spec["id"]
            ev.mkdir(parents=True, exist_ok=True)
            (ev / "decoy.patch").write_text(decoy_patch)
            results = {}
            for name, patch in [("nop", None), ("oracle", ref_patch), ("decoy", decoy_patch)]:
                with tempfile.TemporaryDirectory() as tmp:
                    results[name] = run_variant(repo, tdir, patch, Path(tmp))
            gate = {
                "nop_reward_is_0": results["nop"]["reward"] == 0.0 and results["nop"]["regression_failed"] == 0,
                "oracle_reward_is_1": results["oracle"]["reward"] == 1.0,
                "decoy_rejected": results["decoy"]["reward"] < 1.0,
            }
            report = {
                "task": spec["id"], "base_commit": BASE_COMMIT, "base_tag": BASE_TAG,
                "decoy_description": spec["decoy_description"],
                "gate": gate, "passed": all(gate.values()), "results": results,
            }
            (ev / "validation.json").write_text(json.dumps(report, indent=2))
            summary.append(report)
            flag = "PASS" if report["passed"] else "FAIL"
            print(f"[taskforge]   gate {flag}: nop={results['nop']['reward']} oracle={results['oracle']['reward']} "
                  f"decoy={results['decoy']['reward']}")

    if a.validate:
        (a.evidence / "summary.json").write_text(json.dumps(
            [{"task": r["task"], "passed": r["passed"], **{k: r["results"][k]["reward"] for k in r["results"]}}
             for r in summary], indent=2))
        if not all(r["passed"] for r in summary):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
