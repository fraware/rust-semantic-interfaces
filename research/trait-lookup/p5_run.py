"""Run selected real Kani+CBMC proofs under a trace or injected-fault build.

This independently records every runtime site probe, harness selection, exit
status, full log and binary hash. No test cases are selected by result.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from e2e_cases import CASES, KANI_SHA
from e2e_compare import assess

PROBE_CASES = (
    "same_trait_foo", "same_trait_bar", "other_trait_bar",
    "supertrait", "subtrait", "method_generics"
)
FAULT_CASES = ("same_trait_bar", "other_trait_bar")

MARKERS = {
    "fault_stable": "P5_POISON_STABLE_BAR",
    "fault_legacy": "P5_POISON_LEGACY_BAR",
}


def run(kani: Path, out: Path, mode: str) -> dict:
    """Collect all preselected test outcomes before evaluating the gate."""
    if mode not in {"probe", *MARKERS}:
        raise ValueError(f"unknown execution arm {mode}")
    if not (kani / "scripts/kani").is_file():
        raise ValueError("the Kani driver is unavailable")
    sha = subprocess.check_output(
        ["git", "-C", str(kani), "rev-parse", "HEAD"], text=True
    ).strip()
    if sha != KANI_SHA:
        raise ValueError("unexpected Kani revision")
    compiler = kani / "target/kani/bin/kani-compiler"
    if not compiler.is_file():
        raise ValueError("missing instrumented Kani compiler")
    out.mkdir(parents=True, exist_ok=True)
    names = PROBE_CASES if mode == "probe" else FAULT_CASES
    known = {item.label: item for item in CASES}
    rows = []
    for label in names:
        item = known[label]
        fixture = kani / item.upstream_path
        blob = subprocess.check_output(
            ["git", "-C", str(kani), "hash-object", str(fixture)], text=True
        ).strip()
        if blob != item.blob_sha:
            raise ValueError(f"source drift for {label}")
        args = [
            str(kani / "scripts/kani"), str(fixture),
            "--harness", item.harness, "--exact", *item.flags,
            "--output-format=regular",
        ]
        try:
            p = subprocess.run(
                args, text=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, errors="replace", timeout=240, check=False,
            )
            log, code = p.stdout, p.returncode
        except subprocess.TimeoutExpired as e:
            log = ((e.stdout or b"").decode("utf-8", "replace")
                   if isinstance(e.stdout, bytes) else (e.stdout or ""))
            log += "\nP5_TIMEOUT\n"
            code = 124
        (out / f"{label}.log").write_text(log, encoding="utf-8")
        traces = [
            v.strip() for v in log.splitlines()
            if "P5_CALL" in v and ("stable" in v or "legacy" in v)
        ]
        poisons = [marker for marker in MARKERS.values() if marker in log]
        proof = None
        if mode == "probe":
            # A positive proof must pass even after instrumentation.
            proof = assess(log, code, item.harness, True)
        row = {
            "label": label,
            "harness": item.harness,
            "source_blob": blob,
            "args": args,
            "exit": code,
            "proof": proof,
            "trace": traces,
            "poisons": poisons,
            "log_sha256": hashlib.sha256(log.encode("utf-8")).hexdigest(),
        }
        rows.append(row)
        print(
            "P5_CASE", mode, label, f"exit={code}",
            f"trace={len(traces)}", f"poison={poisons}", flush=True,
        )
    report = {
        "mode": mode,
        "kani_commit": sha,
        "compiler_binary_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "cases": rows,
    }
    (out / "results.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: p5_run.py KANI OUTPUT probe|fault_stable|fault_legacy")
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
