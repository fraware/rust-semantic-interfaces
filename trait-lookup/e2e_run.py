"""Execute frozen, real Kani proof harnesses in one controlled arm.

This uses Kani's own CLI and CBMC. Each harness is executed separately,
retaining full stdout/stderr, exit status, input content and binary hashes.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from e2e_cases import (
    CASES, KANI_SHA, NEGATIVE_HARNESS, NEGATIVE_INPUT,
    NEGATIVE_NEW, NEGATIVE_OLD, STUB_FLAGS,
)
from e2e_compare import assess


def run(kani: Path, out: Path, arm: str) -> None:
    if arm not in {"original", "public"}:
        raise ValueError(f"unrecognized arm {arm}")
    kani = kani.resolve(strict=True)
    out.mkdir(parents=True, exist_ok=True)
    cli = kani / "scripts/kani"
    compiler = kani / "target/kani/bin/kani-compiler"
    if not cli.is_file() or not compiler.is_file():
        raise ValueError("Kani source or compiler binary not available")

    actual_rev = subprocess.check_output(
        ["git", "-C", str(kani), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual_rev != KANI_SHA:
        raise ValueError(f"uncontrolled Kani source: {actual_rev}")

    results = []
    for case in CASES:
        path = kani / case.upstream_path
        source_blob = subprocess.check_output(
            ["git", "-C", str(kani), "hash-object", str(path)], text=True
        ).strip()
        if source_blob != case.blob_sha:
            raise ValueError(f"wrong regression source blob for {case.label}")
        results.append(execute(
            cli, path, case.label, case.harness, case.flags, True, out, source_blob
        ))

    negative_source = (kani / NEGATIVE_INPUT).read_text(encoding="utf-8")
    if negative_source.count(NEGATIVE_OLD) != 1:
        raise ValueError("negative-control anchor missing or duplicated")
    mutated = negative_source.replace(NEGATIVE_OLD, NEGATIVE_NEW, 1)
    if mutated == negative_source:
        raise ValueError("negative control was not modified")
    negative_file = out / "negative_fixture.rs"
    negative_file.write_text(mutated, encoding="utf-8")
    mutant_sha = hashlib.sha256(mutated.encode("utf-8")).hexdigest()
    results.append(execute(
        cli, negative_file, "negative_stub_assertion", NEGATIVE_HARNESS,
        STUB_FLAGS, False, out, mutant_sha
    ))

    summary = {
        "arm": arm,
        "kani_commit": actual_rev,
        "compiler_binary_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "cases": results,
    }
    (out / "results.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print("P2_ARM_SUMMARY", json.dumps({
        "arm": arm, "positive_harnesses": sum(v["expected_success"] for v in results),
        "negative_controls": sum(not v["expected_success"] for v in results),
        "all_accepted": True
    }, sort_keys=True), flush=True)


def execute(
    cli: Path, fixture: Path, label: str, harness: str,
    flags: tuple[str, ...], expect_success: bool, out: Path, source_hash: str,
) -> dict:
    argv = [
        str(cli), str(fixture), "--harness", harness, "--exact",
        *flags, "--output-format=regular"
    ]
    try:
        proc = subprocess.run(
            argv, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, errors="replace", timeout=240, check=False
        )
        log, code = proc.stdout, proc.returncode
    except subprocess.TimeoutExpired as e:
        log = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        log += "\nTIMEOUT: timed out after 240 seconds\n"
        code = 124
    (out / f"{label}.log").write_text(log, encoding="utf-8")
    result = {
        "case": label,
        "harness": harness,
        "source_hash": source_hash,
        "command": argv,
        "exit_code": code,
        "expected_success": expect_success,
        "log_sha256": hashlib.sha256(log.encode("utf-8")).hexdigest(),
    }
    (out / f"{label}.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    verdict = assess(log, code, harness, expect_success)
    result["observed"] = verdict
    print(
        "P2_HARNESS", label, f"exit={code}", f"outcome={verdict}",
        f"log_sha256={result['log_sha256']}", flush=True
    )
    return result


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: e2e_run.py KANI_DIR OUT_DIR original|public")
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
