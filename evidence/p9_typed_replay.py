"""Independent, read-only replay of original P9 typed public lookup Kani proof ZIPs.

No import from the P9 source transformer, task runner, or its two experiment
comparators. Reopens original SHA-pinned archived bytes, checks both Kani
compiler source variants, four binary hashes, all six adversarial semantic
cases plus eleven upstream regressions per source/clock arm, and real CBMC
outcomes. This tests recorded evidence fidelity, not soundness or novel theory.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

from trait_e2e_audit import CASES as UPSTREAM_CASES, select, verify_log

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_KANI_SOURCE = "f596a18456566af93a404c4fd57d439c5d759a06"
P8_LEGACY_SOURCE = "ccba31ee30bc79986d996511d9a92c01a086c215"
PUBLIC_PATH_SOURCE = "764d99b132998c06f736558ddece910cf0ccb02f"
PUBLIC_TYPED_SOURCE = "10f7c48cf77227015621b5b46f715c6128310910"
P6_FIXTURE = "1ad792a08d941ed28dc18abe0765eafbc3d5404d"
SEMANTIC_CASES = (
    ("raw_alpha_only", True),
    ("raw_beta_only", True),
    ("unicode_only", True),
    ("untouched_items", True),
    ("wrong_target_leak", False),
    ("false_original_implementation", False),
)
ARTIFACTS = (
    ("november", 17315877784,
     "104d1b6619104a43d6cba2476bd87cbc9b18f0b2f576b56fae24b720bd037678",
     "9bf41c80c4f6aa222b437f0bcf80d15c632b2867",
     "137d1d49458b73b7b85d2c1599d8730886d65e47"),
    ("december_proposal", 17316211968,
     "c361d3315d8aec8be9584732c949bbf7ccc14cee055dfce62afaf9bcefe64281",
     "e5998cb6b4294dc57ae6c0f9fa95474832b7c632",
     "78147363537551730187a46a130ed2bc2b08a8bd"),
)


def source_line(z: zipfile.ZipFile, file: str, expected: list[str]) -> None:
    text = select(z, file).decode("utf-8").strip()
    if text.split("\t") != expected:
        raise ValueError(f"{file}: source provenance mismatch")


def binary_sha(z: zipfile.ZipFile, variant: str) -> str:
    if variant not in ("path-public", "typed-public"):
        raise ValueError("unapproved source variant")
    tokens = select(z, f"{variant}-compiler.txt").decode("utf-8").split()
    if len(tokens) < 2 or not re.fullmatch(r"[a-f0-9]{64}", tokens[0]):
        raise ValueError(f"{variant}: missing original compiled binary hash")
    return tokens[0]


def verify_selection(command: object, harness: str) -> None:
    if not isinstance(command, list):
        raise ValueError("missing actual runner command")
    try:
        index = command.index("--harness")
    except ValueError as exc:
        raise ValueError("missing required exact harness filter") from exc
    if index + 1 >= len(command) or command[index + 1] != harness:
        raise ValueError(f"wrong selected Kani harness: {harness}")
    if "--exact" not in command:
        raise ValueError(f"substring harness selection is unsafe: {harness}")


def original_log(z: zipfile.ZipFile, path: str, digest: str) -> str:
    original = select(z, path)
    if hashlib.sha256(original).hexdigest() != digest:
        raise ValueError(f"{path}: original verifier log changed")
    return original.decode("utf-8", "replace")


def semantic_cases(z: zipfile.ZipFile, arm: str, kani: str, bin_sha: str) -> dict:
    """Check all six P6 source tasks directly against original Kani log bytes."""
    summary = json.loads(select(z, f"semantic/{arm}/results.json"))
    if summary.get("arm") != arm or summary.get("kani_sha") != kani:
        raise ValueError("semantic source arm mismatched")
    if summary.get("fixture_git_blob") != P6_FIXTURE:
        raise ValueError("wrong frozen P6 input blob")
    if summary.get("compiler_sha256") != bin_sha:
        raise ValueError("semantic task ran an unrecognized Kani binary")
    rows = summary.get("cases")
    if not isinstance(rows, list) or len(rows) != len(SEMANTIC_CASES):
        raise ValueError("missing or repeated P6 tasks")
    if [(r.get("harness"), r.get("should_pass")) for r in rows] != list(SEMANTIC_CASES):
        raise ValueError("P6 case list or expected results changed")
    for record, (harness, should_pass) in zip(rows, SEMANTIC_CASES, strict=True):
        verify_selection(record.get("command"), harness)
        log = original_log(z, f"semantic/{arm}/{harness}.log", record.get("log_sha256"))
        verify_log(log, harness, should_pass, record.get("exit"))
        if record.get("verdict") != ("SUCCESSFUL" if should_pass else "FAILED"):
            raise ValueError("semantic result record disagrees with Kani output")
    return {"checked": len(rows), "successful": 4, "intentionally_failed": 2}


def regression_cases(z: zipfile.ZipFile, arm: str, kani: str, bin_sha: str) -> dict:
    """Check ten upstream pinned Kani regressions and one false assertion."""
    summary = json.loads(select(z, f"regression/{arm}/results.json"))
    if summary.get("arm") != arm or summary.get("kani_commit") != kani:
        raise ValueError("wrong original Kani regression source")
    if summary.get("compiler_binary_sha256") != bin_sha:
        raise ValueError("wrong Kani compiler used in regression harnesses")
    rows = summary.get("cases")
    if not isinstance(rows, list) or len(rows) != len(UPSTREAM_CASES) + 1:
        raise ValueError("missing original Kani regression cases")
    expected_names = [r[0] for r in UPSTREAM_CASES] + ["negative_stub_assertion"]
    if [r.get("case") for r in rows] != expected_names:
        raise ValueError("upstream regression case order or identity changed")
    negative = select(z, f"regression/{arm}/negative_fixture.rs")
    if negative.count(b"assert_eq!(x.foo(), 999);") != 1:
        raise ValueError("missing deliberately false assertion mutation")
    mutated_sha = hashlib.sha256(negative).hexdigest()
    expected = (*UPSTREAM_CASES, ("negative_stub_assertion", "check_stub_trait_a_foo", mutated_sha))
    for record, (label, harness, source_sha) in zip(rows, expected, strict=True):
        correct = label != "negative_stub_assertion"
        if record.get("harness") != harness or record.get("expected_success") != correct:
            raise ValueError(f"{label}: wrong expected original Kani task")
        if record.get("source_hash") != source_sha:
            raise ValueError(f"{label}: wrong input fixture identity")
        verify_selection(record.get("command"), harness)
        log = original_log(z, f"regression/{arm}/{label}.log", record.get("log_sha256"))
        verify_log(log, harness, correct, record.get("exit_code"))
        if record.get("observed") != ("SUCCESSFUL" if correct else "FAILED"):
            raise ValueError("reported regression outcome differs from original CBMC log")
    return {"checked": len(rows), "successful": 10, "intentionally_failed": 1}


def audit_zip(data: bytes, *, profile: str, checksum: str, kani: str, rust: str) -> dict:
    got = hashlib.sha256(data).hexdigest()
    if got != checksum:
        raise ValueError(f"{profile}: wrong original artifact SHA-256")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP CRC check failed")
        version = select(z, "compiler.txt").decode("utf-8")
        if f"commit-hash: {rust}" not in version.splitlines():
            raise ValueError("wrong pinned Rust compiler")
        cbmc = select(z, "cbmc-version.txt").decode("utf-8")
        if not re.search(r"\b6\.11\.0\b", cbmc):
            raise ValueError("wrong CBMC verification backend")
        source_line(z, "legacy-raw-fix.tsv",
                    ["P8_SOURCE", kani, "original", ORIGINAL_KANI_SOURCE, P8_LEGACY_SOURCE])
        source_line(z, "path-public.tsv",
                    ["P8_SOURCE", kani, "public", ORIGINAL_KANI_SOURCE, PUBLIC_PATH_SOURCE])
        source_line(z, "typed-public.tsv",
                    ["P9_TYPED_SOURCE", kani, ORIGINAL_KANI_SOURCE,
                     PUBLIC_PATH_SOURCE, PUBLIC_TYPED_SOURCE])
        typed_diff = select(z, "typed-public-source.patch").decode("utf-8", "replace")
        for marker in ("public_associated_semantic_name", "AssocKind::Fn",
                       "AssocConstData::Named", "AssocTypeData::Normal"):
            if marker not in typed_diff:
                raise ValueError(f"typed source patch lacks required semantic item: {marker}")
        binary_paths = {
            "original": binary_sha(z, "path-public"),
            "public": binary_sha(z, "typed-public"),
        }
        if binary_paths["original"] == binary_paths["public"]:
            raise ValueError("two variant compiler executable hashes are identical")
        rows = []
        for arm in ("original", "public"):
            s = semantic_cases(z, arm, kani, binary_paths[arm])
            r = regression_cases(z, arm, kani, binary_paths[arm])
            rows.append({"variant": "path-public" if arm == "original" else "typed-public",
                         "compiler_binary_sha256": binary_paths[arm],
                         "semantic": s, "regression": r,
                         "total": s["checked"] + r["checked"]})
        semantic_comparison = json.loads(select(z, "semantic/comparison.json"))
        regression_comparison = json.loads(select(z, "regression/comparison.json"))
        if not semantic_comparison.get("outcomes_match") or semantic_comparison.get("cases_per_arm") != 6:
            raise ValueError("original semantic two-arm comparison did not pass")
        if regression_comparison.get("matched_verification_outcomes") != 11:
            raise ValueError("original regression comparison missing selected cases")
        if (regression_comparison.get("positive_harnesses_per_arm") != 10
                or regression_comparison.get("intentional_failed_harnesses_per_arm") != 1
                or regression_comparison.get("same_binary_bytes") is not False
                or regression_comparison.get("original_binary_sha256") != binary_paths["original"]
                or regression_comparison.get("modified_binary_sha256") != binary_paths["public"]):
            raise ValueError("archived regression source arms or binary identities drifted")
        if (semantic_comparison.get("positive_per_arm") != 4
                or semantic_comparison.get("deliberately_failed_per_arm") != 2):
            raise ValueError("archived semantic source arms or expectations drifted")
    return {
        "profile": profile, "original_archive_sha256": got,
        "Kani": kani, "Rust": rust, "arms": rows,
        "checked_harness_outcomes": 34,
        "positive_proofs": 28,
        "intentionally_refuted_proofs": 6,
    }


def original_archives_from_manifest() -> list[bytes]:
    """Resolve and verify canonical Git-backed source provenance."""
    manifest = json.loads((ROOT / "evidence/manifest.json").read_text())
    known = {
        a["id"]: a for record in manifest["runs"] for a in record.get("artifacts", [])
        if a["state"] == "archived"
    }
    sources = []
    for profile, artifact_id, checksum, _, _ in ARTIFACTS:
        record = known.get(artifact_id)
        if record is None or record.get("sha256") != checksum:
            raise ValueError(f"{profile}: missing archive provenance")
        path = ROOT / "evidence" / record["path"]
        if path.name != f"github-actions-artifact-{artifact_id}.zip":
            raise ValueError(f"{profile}: unexpected original artifact name")
        sources.append(path.read_bytes())
    return sources


def main() -> None:
    """Accept archived originals or two direct, unmodified GitHub artifact ZIPs.

    In direct mode, source-provenance checks rely on the fixed artifact IDs
    retrieved by the CI workflow, and cryptographic original ZIP hashes.
    In archive mode they also require the committed Git inventory manifest.
    """
    if len(sys.argv) == 1:
        sources = original_archives_from_manifest()
        provenance = "git-backed original archive"
    elif len(sys.argv) == 3:
        sources = [Path(p).read_bytes() for p in sys.argv[1:]]
        provenance = "direct pinned GitHub Actions artifact download"
    else:
        raise SystemExit("usage: p9_typed_replay.py [NOV_ORIGINAL_ZIP DEC_ORIGINAL_ZIP]")
    outcomes = [
        audit_zip(source, profile=profile, checksum=checksum, kani=kani, rust=rust)
        for source, (profile, _, checksum, kani, rust) in zip(
            sources, ARTIFACTS, strict=True
        )
    ]
    bins = [row["compiler_binary_sha256"] for entry in outcomes for row in entry["arms"]]
    if len(set(bins)) != 4:
        raise ValueError("all four source/compiler executable identities must differ")
    report = {
        "original_archives_checked": len(outcomes),
        "reverified_harness_outcomes": sum(v["checked_harness_outcomes"] for v in outcomes),
        "successfully_verified_proofs": sum(v["positive_proofs"] for v in outcomes),
        "expected_failed_proofs": sum(v["intentionally_refuted_proofs"] for v in outcomes),
        "provenance_mode": provenance,
        "profile_evidence": outcomes,
        "scope": "independent original-ZIP replay, no fresh Kani execution or soundness proof",
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
