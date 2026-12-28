"""Strict cross-arm task-relative check for P6 adversarial semantic cases."""
import json
from pathlib import Path
import sys
from p6_run import CASES, FIXTURE_BLOB


def check(a: dict, b: dict) -> dict:
    if a.get("arm") != "original" or b.get("arm") != "public":
        raise ValueError("wrong variant identities")
    if a.get("kani_sha") != b.get("kani_sha"):
        raise ValueError("different upstream source revisions")
    if a.get("fixture_git_blob") != FIXTURE_BLOB or b.get("fixture_git_blob") != FIXTURE_BLOB:
        raise ValueError("unexpected challenge fixture")
    if a.get("compiler_sha256") == b.get("compiler_sha256"):
        raise ValueError("same binary bytes in original and changed arms")
    for arm in (a, b):
        cases = arm.get("cases", [])
        if len(cases) != len(CASES):
            raise ValueError("missing tests")
        if [(c.get("harness"), c.get("should_pass")) for c in cases] != list(CASES):
            raise ValueError("task names or expectations changed")
        for entry in cases:
            expected = "SUCCESSFUL" if entry["should_pass"] else "FAILED"
            if entry.get("verdict") != expected:
                raise ValueError("incorrect Kani verifier result")
            if entry.get("exit") == 0 and not entry["should_pass"]:
                raise ValueError("negative control erroneously passed")
            if entry.get("exit") != 0 and entry["should_pass"]:
                raise ValueError("positive proof failed")
    if [v["verdict"] for v in a["cases"]] != [v["verdict"] for v in b["cases"]]:
        raise ValueError("behavior difference on the fixed semantic challenge")
    return {
        "source_pin": a["kani_sha"],
        "cases_per_arm": len(CASES),
        "positive_per_arm": sum(ok for _, ok in CASES),
        "deliberately_failed_per_arm": sum(not ok for _, ok in CASES),
        "outcomes_match": True,
        "scope": "adversarial investigator fixture, not representative Kani regression",
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: p6_compare.py OUTPUT")
    out = Path(sys.argv[1])
    result = check(json.loads((out / "original/results.json").read_text()),
                   json.loads((out / "public/results.json").read_text()))
    (out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    print("P6_COMPARISON", json.dumps(result, sort_keys=True))
