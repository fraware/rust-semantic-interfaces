"""Verify identical named Kani compiler unit tests in two compiled arms.

Test parity does not establish full Kani semantic or verification equivalence.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys

TEST_ROW = re.compile(r"^test ([^\s]+) \.\.\. (ok|FAILED|ignored)$")


def parse(log: str) -> dict[str, str]:
    """Collect all named tests, rejecting missing or duplicate records."""
    found: dict[str, str] = {}
    for line in log.splitlines():
        match = TEST_ROW.match(line.strip())
        if match:
            name, outcome = match.groups()
            if name in found:
                raise ValueError(f"duplicate test record: {name}")
            found[name] = outcome
    if not found:
        raise ValueError("no named Kani unit tests captured")
    return found


def compare(original: str, revised: str) -> dict[str, object]:
    """Require exactly the same nonempty successful named outcome table."""
    a, b = parse(original), parse(revised)
    if a != b:
        missing = sorted(a.keys() ^ b.keys())
        different = sorted(k for k in a.keys() & b.keys() if a[k] != b[k])
        raise ValueError(f"test outcome drift: missing={missing}, changed={different}")
    if any(v != "ok" for v in a.values()):
        raise ValueError("common failed or ignored tests do not establish success")
    return {
        "selected_tests": len(a),
        "outcomes_match": True,
        "all_passed": True,
        "scope": "two compiled Kani compiler unit-test arms, not whole Kani",
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: compare_kani.py OUTPUT_DIRECTORY")
    directory = Path(sys.argv[1])
    for arm in ("original", "public"):
        if (directory / f"{arm}-exit.txt").read_text().strip() != "0":
            raise ValueError(f"nonzero exit code from {arm}")
    answer = compare(
        (directory / "original.log").read_text(encoding="utf-8", errors="replace"),
        (directory / "public.log").read_text(encoding="utf-8", errors="replace"),
    )
    (directory / "comparison.json").write_text(json.dumps(answer, indent=2) + "\n")
    print("KANI_TRAIT_RESULT", json.dumps(answer, sort_keys=True))
