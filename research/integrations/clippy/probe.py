"""Turn native Cargo Clippy JSON diagnostics into semantic compatibility decisions.

Public adapter interface:
    python3 probe.py /path/to/Cargo.toml clippy::lint_name

The included 'bad'/'good' aliases are retained solely for the pinned pilot.
This adapter executes actual Cargo Clippy, never simulates lint decisions.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

LINT = "clippy::len_zero"
LINT_CODE = re.compile(r"clippy::[a-z][a-z0-9_]*\Z")
CRATES = {
    "bad": Path("fixtures/len_zero_bad/Cargo.toml"),
    "good": Path("fixtures/len_zero_good/Cargo.toml"),
}


def extract_diagnostics(output: str, lint: str = LINT) -> tuple[bool, int, int]:
    """Count unique lint *source sites*, never repeated target compilations.

    If two workspace packages have the same src/lib.rs line/column,
    their distinct Cargo package IDs preserve both findings. Identical
    locations in a library and its test build count as one source finding.
    """
    if not LINT_CODE.fullmatch(lint):
        raise ValueError(f"unsupported Clippy lint identifier: {lint!r}")
    diagnostics: list[tuple[str, dict]] = []
    finished: list[bool] = []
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
            package = event.get("package_id")
            if not isinstance(package, str) or not package:
                raise ValueError("Cargo compiler-message has no package provenance")
            diagnostics.append((package, diagnostic))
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
    if any(d.get("level") == "error" for _, d in diagnostics):
        raise ValueError("Clippy reported a compiler error")

    sites: set[tuple[str, str, int, int]] = set()
    for package, diagnostic in diagnostics:
        code = diagnostic.get("code")
        if not isinstance(code, dict) or code.get("code") != lint:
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
        sites.add((package, path, line, column))
    lint_count = len(sites)
    return lint_count > 0, lint_count, len(diagnostics)


def _arguments(argv: list[str], working_dir: Path) -> tuple[Path, str]:
    """Permit fixture aliases or one caller-specified manifest and lint."""
    if len(argv) == 1 and argv[0] in CRATES:
        manifest = working_dir / CRATES[argv[0]]
        lint = LINT
    elif len(argv) == 2:
        manifest = Path(argv[0])
        if not manifest.is_absolute():
            manifest = working_dir / manifest
        lint = argv[1]
    else:
        raise ValueError("usage: python3 probe.py Cargo.toml clippy::lint_name")
    if not LINT_CODE.fullmatch(lint):
        raise ValueError(f"invalid Clippy lint code {lint!r}")
    manifest = manifest.resolve(strict=True)
    if not manifest.is_file() or manifest.name != "Cargo.toml":
        raise ValueError(f"expected existing Cargo.toml manifest, got {manifest}")
    return manifest, lint


def registered(help_text: str, lint: str) -> bool:
    """Check individual lint rows in clippy-driver -W help, excluding groups."""
    names = {cols[0].replace("-", "_") for line in help_text.splitlines()
             if len(cols := line.split()) >= 3 and cols[0].startswith("clippy::")
             and cols[1] in {"allow", "warn", "deny", "forbid"}}
    if "clippy::len_zero" not in names:
        raise ValueError("unrecognized Clippy lint registry")
    return lint in names


def main(argv: list[str]) -> int:
    strict = argv[:1] == ["--require-lint"]
    if strict:
        argv = argv[1:]
    working_dir = Path(__file__).resolve().parent
    try:
        crate, lint = _arguments(argv, working_dir)
    except (OSError, ValueError) as exc:
        print(f"invalid Clippy consumer request: {exc}", file=sys.stderr)
        return 2
    if strict:
        try:
            proc = subprocess.run(["clippy-driver", "-W", "help"], capture_output=True,
                                  text=True, timeout=30, check=True)
            print("CLIPPY_REGISTRY " + json.dumps(proc.stdout), file=sys.stderr)
            if not registered(proc.stdout, lint):
                print(json.dumps({"schema_version": 1, "decisions": {},
                                  "unsupported": [lint + ".present", lint + ".count"]}))
                return 0
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"failed to read Clippy registry: {exc}", file=sys.stderr)
            return 3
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
        hit, count, messages = extract_diagnostics(proc.stdout, lint)
    except ValueError as exc:
        print(f"invalid Clippy evidence: {exc}", file=sys.stderr)
        return 3
    print(json.dumps({
        "schema_version": 1,
        "decisions": {
            f"{lint}.present": hit,
            f"{lint}.count": count,
        },
        "unsupported": [],
    }, sort_keys=True))
    print(
        f"PARSED_CLIPPY_MESSAGES {messages}; SELECTED_LINT {lint}; "
        f"UNIQUE_SOURCE_FINDINGS {count}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
