"""Independent acceptance oracle for end-to-end Kani verification outcomes.

A success exit is insufficient: check named harness, actual checked property,
Kani's final verification verdict, and absence of compiler failure.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

from e2e_cases import CASES

ANSI = re.compile(r"\x1b\[[0-9;]*m")
HARNESS = re.compile(r"^\s*Checking harness\s+(.+?)\.\.\.\s*$", re.MULTILINE)
VERIFICATION = re.compile(r"\bVERIFICATION\s*:\s*-\s*(SUCCESSFUL|FAILED)\b")
STATUS = re.compile(r"\bStatus\s*:\s*(SUCCESS|FAILURE)\b")
CHECK = re.compile(r"^\s*Check\s+\d+\s*:", re.MULTILINE)
FATAL = ("internal compiler error", "thread 'rustc' panicked", "TIMEOUT:")


def assess(output: str, exit_code: int, harness: str, expected_success: bool) -> str:
    """Fail closed if a selected proof was not actually checked as intended."""
    clean = ANSI.sub("", output)
    if any(v in clean for v in FATAL):
        raise ValueError(f"{harness}: compiler crash, ICE or timeout")
    names = HARNESS.findall(clean)
    if len(names) != 1 or names[0].split("::")[-1] != harness:
        raise ValueError(f"{harness}: wrong number or identity of harnesses: {names}")
    checks = CHECK.findall(clean)
    if not checks:
        raise ValueError(f"{harness}: no individual proof checks were reported")
    finals = VERIFICATION.findall(clean)
    if len(finals) != 1:
        raise ValueError(f"{harness}: expected one final verification verdict, got {finals}")
    statuses = STATUS.findall(clean)
    if expected_success:
        if exit_code != 0 or finals[0] != "SUCCESSFUL":
            raise ValueError(f"{harness}: positive proof did not succeed")
        if not statuses or any(s == "FAILURE" for s in statuses):
            raise ValueError(f"{harness}: nontrivial successful property check missing")
        return "SUCCESSFUL"
    if exit_code == 0 or finals[0] != "FAILED":
        raise ValueError(f"{harness}: negative control was not refuted")
    if "FAILURE" not in statuses:
        raise ValueError(f"{harness}: failed property evidence absent")
    return "FAILED"


def compare(original: dict, public: dict) -> dict:
    """Compare exact frozen cases and intentional-failure control by name."""
    wanted = {c.label: (c.harness, True) for c in CASES}
    wanted["negative_stub_assertion"] = ("check_stub_trait_a_foo", False)
    records = []
    bins = []
    for arm, summary in (("original", original), ("public", public)):
        if summary.get("arm") != arm:
            raise ValueError(f"mislabeled arm {arm}")
        if len(summary.get("cases", [])) != len(wanted):
            raise ValueError(f"incomplete {arm} run")
        mapped = {r["case"]: r for r in summary["cases"]}
        if len(mapped) != len(wanted) or set(mapped) != set(wanted):
            raise ValueError(f"wrong or duplicate {arm} cases")
        for label, (harness, success) in wanted.items():
            r = mapped[label]
            if r["harness"] != harness or r["expected_success"] != success:
                raise ValueError(f"{arm} did not run frozen task {label}")
            observed = "SUCCESSFUL" if success else "FAILED"
            if r.get("observed") != observed:
                raise ValueError(f"{arm} produced incorrect result for {label}")
        records.append(mapped)
        bins.append(summary["compiler_binary_sha256"])
    if original["kani_commit"] != public["kani_commit"]:
        raise ValueError("provider source revisions changed")
    for label in wanted:
        a, b = records[0][label], records[1][label]
        if a["source_hash"] != b["source_hash"]:
            raise ValueError(f"fixture content drift: {label}")
        if a["observed"] != b["observed"]:
            raise ValueError(f"verification outcome drift: {label}")
    return {
        "cases_per_arm": len(wanted),
        "positive_harnesses_per_arm": len(CASES),
        "intentional_failed_harnesses_per_arm": 1,
        "matched_verification_outcomes": len(wanted),
        "original_binary_sha256": bins[0],
        "modified_binary_sha256": bins[1],
        "same_binary_bytes": bins[0] == bins[1],
        "scope": "selected real Kani+CBMC regression harnesses on pinned sources",
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: e2e_compare.py EVIDENCE_DIR")
    root = Path(sys.argv[1])
    output = compare(
        json.loads((root / "original/results.json").read_text()),
        json.loads((root / "public/results.json").read_text()),
    )
    (root / "comparison.json").write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print("P2_COMPARISON", json.dumps(output, sort_keys=True))
