"""Reward rule shared by the in-container verifier (tests/test.sh) and the local
validator, so local evidence and Harbor scoring can't drift apart.

  * any pass_to_pass (regression) test not passing  -> 0.0
  * otherwise -> fraction of fail_to_pass (feature) tests that passed
Stdlib only: runs inside the task container without extra dependencies.
"""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def _outcomes(junit: Path, strip_prefix: bool) -> dict[str, str]:
    out: dict[str, str] = {}
    if not Path(junit).exists():
        return out
    for case in ET.parse(junit).iter("testcase"):
        cls, name = case.get("classname", ""), case.get("name", "")
        if strip_prefix:
            key = name  # feature ids are recorded without the file prefix
        else:
            key = cls.replace(".", "/") + ".py::" + name
            # classname for class-based tests: tests.test_x.TestY -> tests/test_x.py::TestY::name
            parts = cls.split(".")
            for i in range(len(parts), 0, -1):
                if parts[i - 1].startswith("test_"):
                    key = "/".join(parts[:i]) + ".py::" + "::".join(parts[i:] + [name])
                    break
        status = "passed"
        for child in case:
            if child.tag in ("failure", "error"):
                status = "failed"
            elif child.tag == "skipped":
                status = "skipped"
        out[key] = status
    return out


def compute_reward(regression_xml, feature_xml, fail_to_pass, pass_to_pass) -> dict:
    reg = _outcomes(regression_xml, strip_prefix=False)
    feat = _outcomes(feature_xml, strip_prefix=True)
    # A regression test "fails" if it was collected at baseline, passed there,
    # and now fails or disappears. Skips are allowed (platform-dependent tests).
    reg_failed = [t for t in pass_to_pass if reg.get(t, "missing") in ("failed", "missing")]
    feat_passed = [t for t in fail_to_pass if feat.get(t) == "passed"]
    if reg_failed:
        reward = 0.0
    else:
        reward = round(len(feat_passed) / len(fail_to_pass), 4) if fail_to_pass else 0.0
    return {
        "reward": reward,
        "feature_passed": len(feat_passed),
        "feature_total": len(fail_to_pass),
        "regression_failed": len(reg_failed),
        "regression_total": len(pass_to_pass),
        "regression_failed_sample": reg_failed[:10],
    }


if __name__ == "__main__":
    # usage: reward.py regression.xml feature.xml fail_to_pass.json pass_to_pass.json
    r = compute_reward(Path(sys.argv[1]), Path(sys.argv[2]),
                       json.loads(Path(sys.argv[3]).read_text()), json.loads(Path(sys.argv[4]).read_text()))
    print(json.dumps(r))
    print(r["reward"], file=open(sys.argv[5], "w") if len(sys.argv) > 5 else sys.stdout)
