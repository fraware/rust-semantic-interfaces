"""Translate real Cargo Clippy JSON diagnostics to the compatibility-kit v1 protocol.

Executes native Clippy, checks Cargo JSON events, and writes complete native
diagnostics to stderr. This consumer-specific adapter does not modify Clippy.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile

LINT = "clippy::len_zero"
CRATES = {
    "bad": Path("fixtures/len_zero_bad/Cargo.toml"),
    "good": Path("fixtures/len_zero_good/Cargo.toml"),
}


def extract_diagnostics(output: str) -> tuple[bool, int, int]:
    """Parse Cargo JSON-lines output; reject malformed and incomplete results."""
    diagnostics = []
    finished = []
    artifacts = 0
    for line in output.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Clippy emitted non-JSON Cargo event: {line[:160]}") from exc
        if not isinstance(event, dict):
            raise ValueError("Cargo JSON event is not an object")
        reason = event.get("reason")
        if reason == "compiler-message":
            diagnostic = event.get("message")
            if not isinstance(diagnostic, dict):
                raise ValueError("Cargo compiler-message has no valid message")
            diagnostics.append(diagnostic)
        elif reason == "compiler-artifact":
            artifacts += 1
        elif reason == "build-finished":
            if type(event.get("success")) is not bool:
                raise ValueError("Cargo build-finished has no boolean success")
            finished.append(event["success"])
    if finished != [True]:
        raise ValueError(f"Clippy did not report one successful build: {finished}")
    if not artifacts:
        raise ValueError("Clippy produced no compiler artifact")
    if any(d.get("level") == "error" for d in diagnostics):
        raise ValueError("Clippy reported a compiler error")
    # Cargo --all-targets invokes Clippy for library and test targets. A
    # diagnostic at the same original source span is one user-facing finding,
    # even when multiple compilation targets emit it. Distinct spans count.
    sites: set[tuple[str, int, int]] = set()
    for diagnostic in diagnostics:
        code = diagnostic.get("code")
        if not isinstance(code, dict) or code.get("code") != LINT:
            continue
        spans = diagnostic.get("spans")
        if not isinstance(spans, list):
            raise ValueError("selected lint has no original source span list")
        primary = [span for span in spans
                   if isinstance(span, dict) and span.get("is_primary") is True]
        if len(primary) != 1:
            raise ValueError("selected lint must have exactly one primary source span")
        span = primary[0]
        path, line, column = (span.get("file_name"), span.get("line_start"),
                              span.get("column_start"))
        if (not isinstance(path, str) or not path
                or type(line) is not int or line < 1
                or type(column) is not int or column < 1):
            raise ValueError("selected lint has malformed primary source location")
        sites.add((path, line, column))
    lint_count = len(sites)
    return lint_count > 0, lint_count, len(diagnostics)


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in CRATES:
        print(f"usage: python3 probe.py {'|'.join(CRATES)}", file=sys.stderr)
        return 2
    working_dir = Path(__file__).resolve().parent
    crate = working_dir / CRATES[argv[0]]
    if not crate.is_file():
        print(f"missing Clippy fixture: {crate}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="rust-compat-clippy-") as target:
        args = [
            "cargo", "clippy",
            "--offline",
            "--manifest-path", str(crate),
            "--target-dir", target,
            "--message-format=json",
            "--all-targets",
        ]
        try:
            proc = subprocess.run(
                args, cwd=working_dir, text=True, capture_output=True,
                errors="replace", timeout=150, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"failed to invoke real Clippy: {exc}", file=sys.stderr)
            return 3
    print("CARGO_CLIPPY_COMMAND " + json.dumps(args), file=sys.stderr)
    print("CARGO_CLIPPY_EXIT " + str(proc.returncode), file=sys.stderr)
    print("CARGO_CLIPPY_NATIVE_STDOUT_BEGIN", file=sys.stderr)
    print(proc.stdout, file=sys.stderr)
    print("CARGO_CLIPPY_NATIVE_STDERR_BEGIN", file=sys.stderr)
    print(proc.stderr, file=sys.stderr)
    if proc.returncode:
        print("Clippy did not complete successfully", file=sys.stderr)
        return 3
    try:
        hit, count, messages = extract_diagnostics(proc.stdout)
    except ValueError as exc:
        print(f"invalid Clippy evidence: {exc}", file=sys.stderr)
        return 3
    print(
        json.dumps(
            {
                "schema_version": 1,
                "decisions": {
                    "clippy::len_zero.present": hit,
                    "clippy::len_zero.count": count,
                },
                "unsupported": [],
            },
            sort_keys=True,
        )
    )
    print(f"PARSED_CLIPPY_MESSAGES {messages}; SELECTED_LINT_COUNT {count}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
