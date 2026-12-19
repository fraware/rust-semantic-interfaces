"""Independent read-only verification of the original P8 raw-name repair ZIPs.

Different source and parsing code from the original P8 source transformer and
proof-output checker. Validates original archived bytes, compiler and source
identities, all six real Kani+CBMC proof logs per source/clock arm, and two
different compiled client variants. It does not execute Kani or prove soundness.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

from trait_e2e_audit import select, verify_log

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_RESOLVER = "f596a18456566af93a404c4fd57d439c5d759a06"
CORRECTED_LEGACY = "ccba31ee30bc79986d996511d9a92c01a086c215"
CORRECTED_PUBLIC = "764d99b132998c06f736558ddece910cf0ccb02f"
FIXTURE = "1ad792a08d941ed28dc18abe0765eafbc3d5404d"
CASES = (
    ("raw_alpha_only", True),
    ("raw_beta_only", True),
    ("unicode_only", True),
    ("untouched_items", True),
    ("wrong_target_leak", False),
    ("false_original_implementation", False),
)
ARTIFACTS = (
    ("november", 17316335573,
     "990e85d5e842ada38690c359227f109987de8bee185c2e6e0af9d5153c1faf26",
     "9bf41c80c4f6aa222b437f0bcf80d15c632b2867",
     "137d1d49458b73b7b85d2c1599d8730886d65e47"),
    ("december_proposal", 17316390432,
     "dbca68ed2eb147153dea1527212fe0108d3092b378a5f4b9707e944657c11d9e",
     "e5998cb6b4294dc57ae6c0f9fa95474832b7c632",
     "78147363537551730187a46a130ed2bc2b08a8bd"),
)


def record_source(z: zipfile.ZipFile, filename: str, expected_mode: str,
                  expected_blob: str, upstream: str) -> None:
    """Check original Git identity record, not an experiment summary claim."""
    text = select(z, filename).decode("utf-8").strip()
    parts = text.split("\t")
    if parts != ["P8_SOURCE", upstream, expected_mode, ORIGINAL_RESOLVER, expected_blob]:
        raise ValueError(f"{filename}: source transform provenance mismatch: {text!r}")


def parse_arm(z: zipfile.ZipFile, arm: str, upstream: str) -> dict:
    """Independently interpret one original real verifier-arm artifact."""
    if arm not in ("original", "public"):
        raise ValueError("unregistered experimental arm")
    raw = select(z, f"{arm}/results.json")
    data = json.loads(raw)
    if data.get("arm") != arm or data.get("kani_sha") != upstream:
        raise ValueError(f"{arm}: source arm or provider mismatch")
    if data.get("fixture_git_blob") != FIXTURE:
        raise ValueError(f"{arm}: wrong registered adversarial input")
    compiler_sha = data.get("compiler_sha256")
    if not isinstance(compiler_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", compiler_sha):
        raise ValueError("missing compiler executable SHA-256")
    native_record = select(z, f"{arm}-compiler.txt").decode("utf-8").split()
    if not native_record or native_record[0] != compiler_sha:
        raise ValueError(f"{arm}: binary SHA differs from original build record")
    rows = data.get("cases")
    if not isinstance(rows, list) or len(rows) != len(CASES):
        raise ValueError(f"{arm}: missing task rows")
    observed = [(c.get("harness"), c.get("should_pass")) for c in rows]
    if observed != list(CASES):
        raise ValueError(f"{arm}: changed task identities or expectations")
    positives = 0
    expected_failures = 0
    for case, (name, should_pass) in zip(rows, CASES, strict=True):
        cli = case.get("command")
        if not isinstance(cli, list):
            raise ValueError(f"{arm}/{name}: missing command")
        try:
            index = cli.index("--harness")
        except ValueError as exc:
            raise ValueError("missing selected proof harness") from exc
        if index + 1 >= len(cli) or cli[index + 1] != name or "--exact" not in cli:
            raise ValueError(f"{arm}/{name}: non-exact or incorrect task selection")
        log_bytes = select(z, f"{arm}/{name}.log")
        if hashlib.sha256(log_bytes).hexdigest() != case.get("log_sha256"):
            raise ValueError(f"{arm}/{name}: altered original Kani output log")
        actual_log = log_bytes.decode("utf-8", "replace")
        verify_log(actual_log, name, should_pass, case.get("exit"))
        expected = "SUCCESSFUL" if should_pass else "FAILED"
        if case.get("verdict") != expected:
            raise ValueError(f"{arm}/{name}: claimed outcome differs from original log")
        positives += int(should_pass)
        expected_failures += int(not should_pass)
    return {
        "source_arm": arm, "binary_sha256": compiler_sha,
        "verified_proofs": positives, "intentionally_refuted_proofs": expected_failures,
        "independently_checked_case_outcomes": len(rows),
    }


def audit_zip(data: bytes, *, source: str, expected_sha: str, upstream: str,
              compiler: str) -> dict:
    """Verify one original GitHub Actions artifact and both source arms."""
    observed = hashlib.sha256(data).hexdigest()
    if observed != expected_sha:
        raise ValueError(f"{source}: source archive bytes changed")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP CRC check failed")
        version = select(z, "compiler.txt").decode("utf-8")
        if f"commit-hash: {compiler}" not in version.splitlines():
            raise ValueError("wrong pinned Rust compiler")
        cbmc = select(z, "cbmc-version.txt").decode("utf-8")
        if not re.search(r"\b6\.11\.0\b", cbmc):
            raise ValueError("wrong CBMC backend")
        record_source(z, "original-fix-source.tsv", "original", CORRECTED_LEGACY, upstream)
        record_source(z, "refactor.tsv", "public", CORRECTED_PUBLIC, upstream)
        arms = [parse_arm(z, variant, upstream) for variant in ("original", "public")]
        comparison = json.loads(select(z, "comparison.json"))
        if comparison.get("source_pin") != upstream or comparison.get("cases_per_arm") != 6:
            raise ValueError("inconsistent original experiment comparison scope")
        if not comparison.get("outcomes_match"):
            raise ValueError("original verifier reported a mismatch")
        if comparison.get("positive_per_arm") != 4 or comparison.get("deliberately_failed_per_arm") != 2:
            raise ValueError("original summary changed registered expectations")
        patch = select(z, "refactor.patch").decode("utf-8", "replace")
        if "kani-compiler/src/kani_middle/resolve.rs" not in patch:
            raise ValueError("wrong modified Kani source path")
    if arms[0]["binary_sha256"] == arms[1]["binary_sha256"]:
        raise ValueError("distinct source variants had identical compiled executable bytes")
    return {
        "profile": source, "original_archive_sha256": observed,
        "source_pin": upstream, "rustc_pin": compiler,
        "arms": arms,
        "total_harness_observations": 12,
        "positive": 8, "expected_failed": 4,
        "validated_scope": "fixed investigator task, not all Rust/Kani name resolution",
    }


def main() -> None:
    manifest = json.loads((ROOT / "evidence/manifest.json").read_text())
    known = {
        a["id"]: a for run in manifest["runs"] for a in run.get("artifacts", [])
        if a["state"] == "archived"
    }
    outcomes = []
    for label, artifact_id, checksum, kani, rust in ARTIFACTS:
        record = known.get(artifact_id)
        if record is None or record.get("sha256") != checksum:
            raise ValueError(f"{label}: archival provenance missing")
        archive = ROOT / "evidence" / record["path"]
        if archive.name != f"github-actions-artifact-{artifact_id}.zip":
            raise ValueError(f"{label}: unexpected artifact path")
        outcomes.append(audit_zip(archive.read_bytes(),
                                  source=label, expected_sha=checksum,
                                  upstream=kani, compiler=rust))
    report = {
        "independent_original_artifact_count": len(outcomes),
        "verified_harness_outcomes": sum(v["total_harness_observations"] for v in outcomes),
        "successful_proofs": sum(v["positive"] for v in outcomes),
        "deliberately_failed_proofs": sum(v["expected_failed"] for v in outcomes),
        "profiles": outcomes,
        "limitation": "original artifact log replay, not an independent experiment or proof",
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
