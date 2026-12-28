"""Four-arm named Kani regression comparison: archived old pin vs proposal.

Archived baseline is content-addressed. The upgraded compiler is a proposed
PR, not a landed event, and this comparison is retrospective observational.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

from compare_kani import compare, parse

ARCHIVE_SHA256 = "6d9254e8ba9d31fce31a39601814a3e54ca019ce6f29201bcfcc0cda65bd43ef"
ARCHIVE_REL = "evidence/archives/github-actions-artifact-17306711245.zip"
OLD_KANI = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
PROPOSED_KANI = "e5998cb6b4294dc57ae6c0f9fa95474832b7c632"


def archive_logs(data: bytes) -> dict[str, str]:
    """Accept only a single immutable archived record per required member."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() is not None:
            raise ValueError("archive ZIP CRC check failed")
        result = {}
        for file in ("original.log", "public.log", "comparison.json"):
            matches = [
                name for name in archive.namelist()
                if Path(name).name == file and not name.endswith("/")
            ]
            if len(matches) != 1:
                raise ValueError(f"{file}: expected one artifact file, got {matches}")
            result[file] = archive.read(matches[0]).decode("utf-8")
    return result


def compare_evolution(old_zip: bytes, proposed_original: str, proposed_public: str) -> dict:
    """Compare exact named tests across two compiler pins and two client arms."""
    observed = hashlib.sha256(old_zip).hexdigest()
    if observed != ARCHIVE_SHA256:
        raise ValueError(f"prior archive bytes changed: {observed}")
    original = archive_logs(old_zip)
    report = json.loads(original["comparison.json"])
    if report.get("selected_tests") != 18 or not report.get("all_passed"):
        raise ValueError("archived P1 test acceptance does not match registered evidence")
    old_baseline, old_migrated = original["original.log"], original["public.log"]
    old_result = compare(old_baseline, old_migrated)
    proposed_result = compare(proposed_original, proposed_public)
    old_table = parse(old_baseline)
    upgraded_table = parse(proposed_original)
    if old_table != upgraded_table:
        missing = sorted(old_table.keys() ^ upgraded_table.keys())
        different = sorted(
            n for n in old_table.keys() & upgraded_table.keys()
            if old_table[n] != upgraded_table[n]
        )
        raise ValueError(f"cross-pin regression drift: missing={missing}, changed={different}")
    if len(old_table) != 18:
        raise ValueError("wrong number of historical test identities")
    return {
        "old_kani_commit": OLD_KANI,
        "proposed_kani_commit": PROPOSED_KANI,
        "prior_archive_sha256": observed,
        "named_test_count_per_arm": 18,
        "arms": [
            "base/original", "base/public", "proposal/original", "proposal/public"
        ],
        "matched_named_test_outcomes": 72,
        "old_result": old_result,
        "proposed_result": proposed_result,
        "all_passed": True,
        "limitation": "proposed PR source and selected unit tests, no landed or avoided-repair claim",
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: proposed_compare.py REPO_ROOT OUTPUT_DIR")
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    report = compare_evolution(
        (root / ARCHIVE_REL).read_bytes(),
        (out / "original.log").read_text(encoding="utf-8", errors="replace"),
        (out / "public.log").read_text(encoding="utf-8", errors="replace"),
    )
    (out / "evolution-comparison.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    print("PROPOSED_EVOLUTION", json.dumps({
        "arms": 4,
        "named_test_count_per_arm": 18,
        "matched_named_test_outcomes": 72,
        "all_passed": True
    }, sort_keys=True))
