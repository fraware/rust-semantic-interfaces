"""Frozen investigator-designed raw-identifier Kani verification challenge.

The fixed two negative controls check wrong-target leakage and whether the
original method is actually replaced, respectively. All proof outcomes are
checked through Kani+CBMC; a compiler crash is never a successful negative.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from e2e_compare import assess

FIXTURE_BLOB = "1ad792a08d941ed28dc18abe0765eafbc3d5404d"
CASES = (
    ("raw_alpha_only", True),
    ("raw_beta_only", True),
    ("unicode_only", True),
    ("untouched_items", True),
    ("wrong_target_leak", False),
    ("false_original_implementation", False),
)


def run(kani: Path, fixture: Path, out: Path, arm: str, pin: str) -> dict:
    if arm not in {"original", "public"}:
        raise ValueError(f"unregistered arm {arm}")
    if pin not in {
        "9bf41c80c4f6aa222b437f0bcf80d15c632b2867",
        "e5998cb6b4294dc57ae6c0f9fa95474832b7c632",
    }:
        raise ValueError("unapproved Kani provider pin")
    k = subprocess.check_output(
        ["git", "-C", str(kani), "rev-parse", "HEAD"], text=True
    ).strip()
    if k != pin:
        raise ValueError("provider source drift")
    blob = subprocess.check_output(["git", "hash-object", str(fixture)], text=True).strip()
    if blob != FIXTURE_BLOB:
        raise ValueError("adversarial source changed")
    compiler = kani / "target/kani/bin/kani-compiler"
    if not compiler.is_file():
        raise ValueError("Kani compiler missing")
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for harness, should_pass in CASES:
        command = [
            str(kani / "scripts/kani"), str(fixture),
            "--harness", harness, "--exact", "-Z", "stubbing",
            "--output-format=regular",
        ]
        try:
            p = subprocess.run(
                command, text=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, errors="replace", timeout=240, check=False,
            )
            log, code = p.stdout, p.returncode
        except subprocess.TimeoutExpired as e:
            log = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            log += "\nP6_TIMEOUT\n"
            code = 124
        (out / f"{harness}.log").write_text(log, encoding="utf-8")
        try:
            verdict = assess(log, code, harness, should_pass)
        except ValueError:
            print(
                f"P6_INVALID_BASELINE_OR_VERDICT arm={arm} harness={harness} exit={code}",
                file=sys.stderr,
                flush=True,
            )
            print("P6_ORIGINAL_KANI_LOG_TAIL\n" + log[-9500:], file=sys.stderr, flush=True)
            raise
        row = {
            "harness": harness,
            "should_pass": should_pass,
            "verdict": verdict,
            "exit": code,
            "command": command,
            "log_sha256": hashlib.sha256(log.encode("utf-8")).hexdigest(),
        }
        records.append(row)
        print(f"P6_HARNESS\t{arm}\t{harness}\t{verdict}\texit={code}", flush=True)
    summary = {
        "arm": arm, "kani_sha": k, "fixture_git_blob": blob,
        "compiler_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "cases": records,
    }
    (out / "results.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit("usage: p6_run.py KANI_DIR FIXTURE OUT original|public KANI_PIN")
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5])
